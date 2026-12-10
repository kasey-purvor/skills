#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "requests>=2.31",
#   "playwright>=1.45",
#   "beautifulsoup4>=4.12",
#   "lxml>=5.0",
# ]
# ///
"""Deep Research on Reddit: the mechanical steps, on a research folder you name (--dir).

Run every command as `uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py <command>
--dir <research-dir>`. In order:

    init                    research.json and queries.tsv to fill in
    instructions [--force]  the triage, reading and drafting instructions, from research.json
    searches [--wait]       every planned search not yet on disk
    posts                   merge the searches into posts.jsonl
    sample [--wait]         optional: threads to measure from
    measure                 stats.md
    triage-prep [--partial] triage/in/b01.md ... and calibration.md (refuses while searches are unfinished)
    triage-check b01 ...|all
    shortlist               triage.jsonl and shortlist.md
    fetch [--wait]          every shortlisted thread
    read-prep [--partial]   read/in/r01.md ..., bundles.json, coverage.csv (refuses while threads are unfetched)
    read-check r01 ...|all
    draft-prep [--partial]  answer/in/<lane>.md, each lane's summaries (refuses while summaries are missing)
    draft-check <lane>...|all
    status                  every stage, done or not, what is next, and what is not covered

The procedure, and what the agent decides at each stage, is in ../DEEP-RESEARCH.md. Every step
skips work already on disk, so a rerun resumes. Reddit is read through reddit.py (same folder):
its login, page cache, rate-limit counters and stops. Exit codes are reddit.py's (6: run the
same command again after the time printed), plus 8: the files are unfinished or wrong.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import json
import random
import re
import shlex
import statistics as st
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reddit  # noqa: E402  - the skill's reader: fetching, pacing, cache, stops

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL_DIR / "templates"
FILL = "[[FILL"
EXIT_CHECK = 8
KINDS = ["first-hand", "question", "guide", "release", "news", "promotion", "off-topic"]
DECISIONS = ["keep", "maybe", "drop"]
WHERE = ["post", "comments", "both", "none"]
BUCKETS = [(1, 9), (10, 19), (20, 49), (50, 99), (100, 199), (200, 10**6)]
STAT_BUCKETS = [(0, 0)] + BUCKETS
IMG = re.compile(r"i\.redd\.it|preview\.redd\.it|\.(png|jpe?g|gif|webp)\b", re.I)

CONFIG_TEMPLATE = {
    "question": "[[FILL: the question this research answers, in one or two sentences]]",
    "relevant": {"_comment": "A post counts as relevant if its community is listed, its community name contains one of "
                             "the fragments, or its title or body matches the pattern (case-insensitive). Leave all "
                             "three empty to count every post.",
                 "subreddits": [], "subreddit_contains": [], "pattern": ""},
    "tools": ["[[FILL: the products, projects or options compared, lowercase; 'other' is added for you]]"],
    "topics": {"[[FILL: topic-name]]": "[[FILL: what this topic covers]]"},
    "claims": {},
    "lanes": [],
    "triage": {"min_comments": 10, "min_body_chars": 2000, "body_chars": 1500, "batches": 20, "calibration": 15,
               "pilots": 4, "seed": 20261126},
    "read": {"priority": 1, "target_tokens": 65000, "skip_authors": ["AutoModerator", "RemindMeBot"], "fallback_lane": None},
    "sample": {"per": 8, "seed": 20261126},
}


def log(*parts: object) -> None:
    reddit.log(*parts)


class Problems(reddit.Fail):
    """The research files are unfinished or wrong (exit 8): a check found problems, or a step refused
    to run on unfinished work."""

    def __init__(self, message: str):
        super().__init__(message, EXIT_CHECK)


# --------------------------------------------------------------------------- the research folder

def dirs(d: Path) -> dict[str, Path]:
    return {"searches": d / "searches", "threads": d / "threads", "triage_in": d / "triage" / "in",
            "triage_out": d / "triage" / "out", "read_in": d / "read" / "in", "summaries": d / "read" / "summaries",
            "answer_in": d / "answer" / "in"}


def load_config(d: Path, need: tuple[str, ...] = ()) -> dict:
    """research.json, with the defaults filled in. Fields in `need` must be filled in (no [[FILL)."""
    path = d / "research.json"
    if not path.exists():
        raise reddit.Fail(f"no {path}: run `init --dir {d}` first", reddit.EXIT_USAGE)
    try:
        cfg = json.loads(path.read_text())
    except ValueError as e:
        raise reddit.Fail(f"{path} is not valid JSON: {e}", reddit.EXIT_USAGE) from None
    for key, default in CONFIG_TEMPLATE.items():
        if isinstance(default, dict) and key not in ("topics", "claims"):
            cfg[key] = {**{k: v for k, v in default.items() if not k.startswith("_")}, **(cfg.get(key) or {})}
        else:
            cfg.setdefault(key, default)
    unfilled = [k for k in need if FILL in json.dumps(cfg.get(k))]
    if unfilled:
        raise reddit.Fail(f"fill in {', '.join(unfilled)} in {path} first", reddit.EXIT_USAGE)
    cfg["tools"] = [t for t in cfg["tools"] if t != "other"] + ["other"]
    return cfg


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.exists() else []


def write_text(path: Path, text: str) -> None:
    """Write whole or not at all: an interrupted run never leaves a half file that looks done."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def no_fill(path: Path) -> None:
    if not path.exists():
        raise reddit.Fail(f"no {path}: run `instructions` and fill it in first", reddit.EXIT_USAGE)
    n = path.read_text().count(FILL)
    if n:
        raise reddit.Fail(f"{path} still has {n} [[FILL: …]] parts: fill them in first", reddit.EXIT_USAGE)


@contextlib.contextmanager
def pacing(gap: float, jitter: float, cap: int, wait: bool, max_waits: int):
    """Reddit requests spaced `gap` to `gap + jitter` seconds apart, and at most `cap` of Reddit's
    100 per 10 minutes used, the rest left for other sessions (reddit.py reads these at call time)."""
    saved = (reddit.MIN_GAP, reddit.JITTER, reddit.ALLOWANCE_RESERVE, reddit.MAX_WAITS, reddit.LEDGER.may_wait)
    reddit.MIN_GAP, reddit.JITTER = gap, jitter
    reddit.ALLOWANCE_RESERVE = max(0, 100 - cap)
    reddit.MAX_WAITS, reddit.LEDGER.may_wait = max_waits, wait
    try:
        yield
    finally:
        reddit.MIN_GAP, reddit.JITTER, reddit.ALLOWANCE_RESERVE, reddit.MAX_WAITS, reddit.LEDGER.may_wait = saved


def spent() -> str:
    L = reddit.LEDGER
    return (f"{L.credits} credits over {L.fetches} fetches, {L.reddit_requests} Reddit requests"
            + (f", {L.cached} pages from the cache" if L.cached else "") + (f"; {reddit.allowance_note()}" if L.allowance else ""))


# --------------------------------------------------------------------------- init, instructions

QUERIES_HEADER = ("id\tquery\toptions\n"
                  "# One search per line, tab-separated: an id (s01, s02, ...), the query, and optionally options as\n"
                  "# for `reddit.py search`: --sub NAME --sort relevance|top|new|comments --time year --limit 100 --pages N\n")


def cmd_init(d: Path) -> None:
    for p in dirs(d).values():
        p.mkdir(parents=True, exist_ok=True)
    made = []
    if not (d / "research.json").exists():
        write_text(d / "research.json", json.dumps(CONFIG_TEMPLATE, indent=1, ensure_ascii=False) + "\n")
        made.append("research.json")
    if not (d / "queries.tsv").exists():
        write_text(d / "queries.tsv", QUERIES_HEADER)
        made.append("queries.tsv")
    print(f"{d}: " + (f"wrote {', '.join(made)}" if made else "already set up")
          + ". Next: fill in research.json and queries.tsv, then run `instructions` and fill in the [[FILL]] parts "
            "of the three INSTRUCTIONS.md files (stage 1 of DEEP-RESEARCH.md).")


def _tables(cfg: dict) -> dict[str, str]:
    topics = "\n".join(f"| `{k}` | {v} |" for k, v in cfg["topics"].items())
    claims = ("Flag a post with a claim id when it says anything for or against that claim.\n\n| Id | Claim |\n|---|---|\n"
              + "\n".join(f"| {k} | {v} |" for k, v in cfg["claims"].items())) if cfg["claims"] else "(No claims to check.)"
    return {"QUESTION": cfg["question"], "TOPICS_TABLE": "| Topic | Covers |\n|---|---|\n" + topics,
            "TOPIC_NAMES": ", ".join(f"`{k}`" for k in cfg["topics"]), "CLAIMS_TABLE": claims,
            "CLAIM_IDS": ", ".join(f"`{k}`" for k in cfg["claims"]) or "(none)",
            "TOOLS": ", ".join(f"`{t}`" for t in cfg["tools"]), "BODY_CHARS": f"{cfg['triage']['body_chars']:,}"}


INSTRUCTION_FILES = (("triage-instructions.md", Path("triage") / "INSTRUCTIONS.md"),
                     ("reading-instructions.md", Path("read") / "INSTRUCTIONS.md"),
                     ("drafting-instructions.md", Path("answer") / "INSTRUCTIONS.md"))


def cmd_instructions(d: Path, force: bool) -> None:
    """Render the three agents' instructions from the templates and research.json. An existing file
    is left alone; with --force it is rewritten, and the old one kept as INSTRUCTIONS.md.bak-<time>."""
    cfg = load_config(d, need=("question", "tools", "topics"))
    script = f"uv run {Path(__file__).resolve()}"
    values = {**_tables(cfg), "DIR": str(d), "TRIAGE_CHECK": f"{script} triage-check --dir {d} <batch>",
              "READ_CHECK": f"{script} read-check --dir {d} <bundle>", "DRAFT_CHECK": f"{script} draft-check --dir {d} <lane>"}
    for template, rel in INSTRUCTION_FILES:
        out = d / rel
        text = (TEMPLATES / template).read_text()
        for k, v in values.items():
            text = text.replace("{{" + k + "}}", v)
        if out.exists():
            if not force:
                print(f"{out}: already there; left alone (--force rewrites it and keeps the old one as a backup)")
                continue
            if out.read_text() == text:
                print(f"{out}: unchanged")
                continue
            backup = out.with_name(f"{out.name}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
            backup.write_text(out.read_text())
            print(f"{out}: the old one, with any parts you filled in, is kept as {backup}")
        write_text(out, text)
        print(f"{out}: written; fill in its {text.count(FILL)} [[FILL: …]] parts")


# --------------------------------------------------------------------------- searches, posts

def read_queries(d: Path) -> list[dict]:
    rows = []
    for n, line in enumerate((d / "queries.tsv").read_text().splitlines()[1:], 2):
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) == 2:
            parts.append("")                               # no options
        if len(parts) != 3:
            raise reddit.Fail(f"queries.tsv line {n}: want 2 or 3 tab-separated fields (id, query[, options])",
                              reddit.EXIT_USAGE)
        sid, query, opts = parts
        p = argparse.ArgumentParser(prog=f"queries.tsv line {n}", add_help=False)
        p.add_argument("--sub")
        p.add_argument("--sort", default="relevance", choices=["relevance", "top", "new", "comments"])
        p.add_argument("--time", default="all", choices=["hour", "day", "week", "month", "year", "all"])
        p.add_argument("--limit", type=int, default=25)
        p.add_argument("--pages", type=int, default=1)
        try:
            a = p.parse_args(shlex.split(opts))
        except SystemExit:
            raise reddit.Fail(f"queries.tsv line {n}: bad options {opts!r}", reddit.EXIT_USAGE) from None
        rows.append({"id": sid.strip(), "query": query, "sub": a.sub, "sort": a.sort, "time": a.time,
                     "limit": max(1, min(a.limit, 100)), "pages": max(1, a.pages)})
    return rows


def cmd_searches(d: Path, fresh: bool) -> None:
    rows = read_queries(d)
    todo = [q for q in rows if not (d / "searches" / f"{q['id']}.json").exists()]
    log(f"{len(todo)} of {len(rows)} searches to run")
    for n, q in enumerate(todo, 1):
        try:
            res = reddit.search(q["query"].strip() or " ", q["sub"], q["sort"], q["time"], q["limit"], q["pages"],
                                fresh, full_body=True)
        except reddit.Stopped:
            raise
        except reddit.Fail as e:
            if e.code != reddit.EXIT_SCRAPFLY:
                raise
            res = {"results": [], "error": str(e)}        # e.g. a private community: rerunning will not change it
        if res.get("stopped"):                             # stopped after page 1: never save a partial search
            raise reddit.LEDGER.stopped
        for r in res["results"]:
            r.pop("excerpt", None)
        out = {"query": q["query"], "subreddit": q["sub"], "sort": q["sort"], "time": q["time"],
               "results": res["results"], "id": q["id"]}
        if res.get("error") or res.get("incomplete"):
            out["note"] = res.get("error") or res["incomplete"]["detail"]
        write_text(d / "searches" / f"{q['id']}.json", json.dumps(out, ensure_ascii=False, indent=1))
        print(f"{q['id']} ({n}/{len(todo)}): {len(out['results'])} posts" + (f"; {out['note']}" if out.get("note") else ""),
              flush=True)
    print(f"searches done; {spent()}")


def relevance(cfg: dict):
    rel = cfg["relevant"]
    subs = {s.lower() for s in rel.get("subreddits") or []}
    frags = [f.lower() for f in rel.get("subreddit_contains") or []]
    pat = re.compile(rel["pattern"], re.I) if rel.get("pattern") else None

    def is_relevant(p: dict) -> bool:
        if not (subs or frags or pat):
            return True
        sub = (p["subreddit"] or "").lower()
        return bool(sub in subs or any(f in sub for f in frags) or (pat and pat.search(p["title"] + " " + (p.get("body") or ""))))
    return is_relevant


def cmd_posts(d: Path) -> None:
    cfg = load_config(d)
    is_relevant = relevance(cfg)
    posts: dict[str, dict] = {}
    for f in sorted((d / "searches").glob("*.json")):
        res = json.loads(f.read_text())
        for p in res["results"]:
            q = posts.setdefault(p["id"], {**p, "found_by": []})
            q["found_by"].append(res["id"])
            if len(p.get("body") or "") > len(q.get("body") or ""):
                q["body"] = p["body"]
    for p in posts.values():
        p["relevant"] = is_relevant(p)
    write_text(d / "posts.jsonl", "".join(json.dumps(p, ensure_ascii=False) + "\n"
                                          for p in sorted(posts.values(), key=lambda p: p["created"] or "")))
    print(f"{len(posts)} posts, {sum(p['relevant'] for p in posts.values())} relevant -> {d / 'posts.jsonl'}")


# --------------------------------------------------------------------------- fetching threads

def fetch_one(d: Path, tid: str, link: str | None, fresh: bool, max_fetches: int) -> str:
    """Fetch one thread into threads/<id>.json. A thread the run stopped inside is never saved: the
    stop is raised (exit 6), and a rerun fetches it again, mostly from the page cache."""
    try:
        res = reddit.read_thread(link or tid, "best", max_fetches, fresh)
    except reddit.Stopped:
        raise
    except reddit.Fail as e:
        if e.code != reddit.EXIT_SCRAPFLY:
            raise                                          # logged out, usage: stop the step
        _log_fetch(d, {"id": tid, "status": "skipped", "reason": str(e)[:300]})
        return f"skipped: {str(e)[:120]}"
    if reddit.LEDGER.stopped or res["coverage"].get("stopped"):
        raise reddit.LEDGER.stopped or reddit.Stopped("fetch error", "the thread came back partial")
    write_text(d / "threads" / f"{tid}.json", reddit.thread_json(res))
    cov = res["coverage"]
    left = sum(1 for s in res["left_stubs"] if s.why != "removed")
    _log_fetch(d, {"id": tid, "status": "saved", "comments": len(res["comments"]), "reddit_shows": cov["reddit_count"],
                   "links_left": left, "not_loaded": cov.get("not_loaded") or {}})
    return f"{len(res['comments'])} comments of {cov['reddit_count']} shown" + (f", {left} hidden links left" if left else "")


def _log_fetch(d: Path, row: dict) -> None:
    with (d / "fetch.jsonl").open("a") as fh:
        fh.write(json.dumps({**row, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")


def _skipped(d: Path) -> dict[str, str]:
    """Threads a fetch skipped for good (gone, private, ...), with the reason; a later save clears it."""
    out: dict[str, str] = {}
    for r in read_jsonl(d / "fetch.jsonl"):
        if r["status"] == "skipped":
            out[r["id"]] = r.get("reason", "")
        else:
            out.pop(r["id"], None)
    return out


def cmd_fetch(d: Path, priority: int, fresh: bool, max_fetches: int, retry_skipped: bool) -> None:
    rows = read_jsonl(d / "triage" / "triage.jsonl")
    if not rows:
        raise reddit.Fail(f"no {d / 'triage' / 'triage.jsonl'}: run `shortlist` first", reddit.EXIT_USAGE)
    skipped = {} if retry_skipped else _skipped(d)
    todo = [r for r in rows if r["priority"] <= priority and not (d / "threads" / f"{r['id']}.json").exists()
            and r["id"] not in skipped]
    log(f"{len(todo)} threads to fetch at priority <= {priority}" + (f" ({len(skipped)} skipped before)" if skipped else ""))
    start = time.time()
    for n, r in enumerate(todo, 1):
        try:
            what = fetch_one(d, r["id"], r.get("permalink"), fresh, max_fetches)
        except reddit.Stopped as e:
            print(f"STOPPED at {r['id']} ({n}/{len(todo)}): {e.detail}; that thread is not saved. {spent()}", flush=True)
            raise
        print(f"{r['id']} ({n}/{len(todo)}): {what}; {time.time() - start:.0f}s", flush=True)
    print(f"fetch done; {spent()}")


def cmd_sample(d: Path, per: int, fresh: bool, max_fetches: int) -> None:
    cfg = load_config(d)
    posts = [p for p in read_jsonl(d / "posts.jsonl") if p["relevant"]]
    rng = random.Random(cfg["sample"]["seed"])
    chosen = []
    for lo, hi in BUCKETS:
        pool = sorted((p for p in posts if lo <= (p["num_comments"] or 0) <= hi), key=lambda p: p["id"])
        chosen += [(f"{lo}-{hi if hi < 10**6 else '+'}", p) for p in rng.sample(pool, min(per, len(pool)))]
    write_text(d / "sample.json", json.dumps([{"bucket": b, "id": p["id"], "num_comments": p["num_comments"],
                                               "title": p["title"]} for b, p in chosen], indent=1))
    todo = [(b, p) for b, p in chosen if not (d / "threads" / f"{p['id']}.json").exists()]
    for n, (bucket, p) in enumerate(todo, 1):
        print(f"{p['id']} [{bucket}] ({n}/{len(todo)}): {fetch_one(d, p['id'], p.get('permalink'), fresh, max_fetches)}",
              flush=True)
    print(f"sample done; {spent()}")


# --------------------------------------------------------------------------- measure

def cmd_measure(d: Path) -> None:
    def label(lo, hi):
        return "0" if hi == 0 else (f"{lo}+" if hi >= 10**6 else f"{lo}-{hi}")

    def bucket_of(n):
        return next(label(lo, hi) for lo, hi in STAT_BUCKETS if lo <= n <= hi)

    def q(xs, p):
        xs = sorted(xs)
        return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else 0

    tok = lambda c: c / 4  # noqa: E731
    fmt = lambda n: f"{n:,.0f}"  # noqa: E731
    posts = read_jsonl(d / "posts.jsonl")
    rel = [p for p in posts if p["relevant"]]
    if not rel:
        raise reddit.Fail("no relevant posts: run `posts` first", reddit.EXIT_USAGE)
    out: list[str] = []
    w = out.append
    w("# Corpus measurements\n")
    w(f"Posts found by the searches: {len(posts):,}. Relevant to the question: {len(rel):,}.")
    w("Each post opens exactly one thread, so the thread count is the same.\n")
    w("## Posts (one per thread)\n")
    bodies = [len(p.get("body") or "") for p in rel]
    titles = [len(p["title"]) for p in rel]
    w(f"- Title: median {st.median(titles):.0f} characters.")
    w(f"- Body: median {st.median(bodies):.0f} characters (~{tok(st.median(bodies)):.0f} tokens), "
      f"mean {st.mean(bodies):.0f}, 90th percentile {q(bodies, .9):,}, longest {max(bodies):,}.")
    w(f"- {sum(1 for b in bodies if b == 0):,} posts have no body text (a link, image or video post).")
    w(f"- All post bodies together: {fmt(sum(bodies))} characters, about {fmt(tok(sum(bodies)))} tokens.\n")
    w("| Comments shown by Reddit | Posts | Comments (Reddit's count) | Median body (chars) |")
    w("|---|---|---|---|")
    by = defaultdict(list)
    for p in rel:
        by[bucket_of(p["num_comments"] or 0)].append(p)
    for lo, hi in STAT_BUCKETS:
        ps = by[label(lo, hi)]
        if ps:
            w(f"| {label(lo, hi)} | {len(ps):,} | {sum(p['num_comments'] or 0 for p in ps):,} | "
              f"{st.median(len(p.get('body') or '') for p in ps):.0f} |")
    w(f"| **all** | **{len(rel):,}** | **{sum(p['num_comments'] or 0 for p in rel):,}** | |\n")
    months = Counter((p["created"] or "")[:7] for p in rel)
    w("Posts by month: " + ", ".join(f"{m} {n}" for m, n in sorted(months.items())) + "\n")
    w("Posts by subreddit: " + ", ".join(f"r/{s} {n}" for s, n in Counter(p["subreddit"] for p in rel).most_common(10)) + "\n")
    threads = {f.stem: json.loads(f.read_text()) for f in sorted((d / "threads").glob("*.json"))}
    w(f"## Comments (from {len(threads)} threads on disk)\n")
    if threads:
        w("| Thread | Bucket | Reddit shows | Served | Top-level | Replies | Removed/deleted | Hidden links left |")
        w("|---|---|---|---|---|---|---|---|")
        top_len, rep_len, depths = [], [], Counter()
        bstats = defaultdict(lambda: {"shown": 0, "served": 0, "top": 0, "rep": 0, "top_chars": 0, "rep_chars": 0})
        for tid, t in threads.items():
            cs = t["comments"]
            shown = t["post"].get("num_comments") or 0
            b = bucket_of(shown)
            top = [c for c in cs if c["depth"] == 0]
            rep = [c for c in cs if c["depth"] > 0]
            for c in cs:
                depths[min(c["depth"], 4)] += 1
                if c["state"] == "normal":
                    (top_len if c["depth"] == 0 else rep_len).append(len(c["text"]))
            s = bstats[b]
            s["shown"] += shown; s["served"] += len(cs); s["top"] += len(top); s["rep"] += len(rep)  # noqa: E702
            s["top_chars"] += sum(len(c["text"]) for c in top); s["rep_chars"] += sum(len(c["text"]) for c in rep)  # noqa: E702
            w(f"| {tid} | {b} | {shown} | {len(cs)} | {len(top)} | {len(rep)} | "
              f"{sum(1 for c in cs if c['state'] != 'normal')} | {len(t['left_stubs'])} |")
        allc = sum(depths.values()) or 1
        w("")
        if top_len and rep_len:
            w(f"- Top-level comment: median {st.median(top_len):.0f} characters (~{tok(st.median(top_len)):.0f} tokens), "
              f"mean {st.mean(top_len):.0f}.")
            w(f"- Reply: median {st.median(rep_len):.0f} characters (~{tok(st.median(rep_len)):.0f} tokens), "
              f"mean {st.mean(rep_len):.0f}.")
        w("- Depth: " + ", ".join(f"{'4+' if k == 4 else k}: {n} ({n / allc:.0%})" for k, n in sorted(depths.items()))
          + " (0 = top-level, 1 = reply to a top-level comment, ...)\n")
        w("## Whole corpus, extrapolated from the threads on disk\n")
        w("| Bucket | Posts | Comments served (est.) | Top-level (est.) | Tokens, top-level only | Tokens, all comments |")
        w("|---|---|---|---|---|---|")
        tot = Counter()
        keys = ["shown", "served", "top", "rep", "top_chars", "rep_chars"]
        for lo, hi in STAT_BUCKETS:
            lb = label(lo, hi)
            ps = by[lb]
            if not ps or lb == "0":
                continue
            s = bstats.get(lb)
            if not s or not s["served"]:
                s = {k: sum(v[k] for v in bstats.values()) for k in keys}
            shown = sum(p["num_comments"] or 0 for p in ps)
            served = shown * s["served"] / max(s["shown"], 1)
            top = served * s["top"] / max(s["served"], 1)
            t_top = tok(top * s["top_chars"] / max(s["top"], 1))
            t_all = t_top + tok((served - top) * s["rep_chars"] / max(s["rep"], 1))
            tot.update({"posts": len(ps), "served": served, "top": top, "t_top": t_top, "t_all": t_all})
            w(f"| {lb} | {len(ps):,} | {fmt(served)} | {fmt(top)} | {fmt(t_top)} | {fmt(t_all)} |")
        w(f"| **all** | **{tot['posts']:,}** | **{fmt(tot['served'])}** | **{fmt(tot['top'])}** | "
          f"**{fmt(tot['t_top'])}** | **{fmt(tot['t_all'])}** |\n")
    write_text(d / "stats.md", "\n".join(out) + "\n")
    print("\n".join(out))


# --------------------------------------------------------------------------- triage

def _post_heading_ids(md: Path) -> list[str]:
    return re.findall(r"^## (\w+) · r/", md.read_text(), re.M) if md.exists() else []


def missing_searches(d: Path) -> list[str]:
    return [q["id"] for q in read_queries(d) if not (d / "searches" / f"{q['id']}.json").exists()]


def to_fetch(d: Path, priority: int) -> list[dict]:
    """Shortlisted threads neither on disk nor skipped for good."""
    skipped = _skipped(d)
    return [r for r in read_jsonl(d / "triage" / "triage.jsonl") if r["priority"] <= priority
            and not (d / "threads" / f"{r['id']}.json").exists() and r["id"] not in skipped]


def refuse_unfinished(what: str, missing: list[str], fix: str) -> None:
    if missing:
        raise Problems(f"{len(missing)} {what}: {' '.join(missing[:12])}{' …' if len(missing) > 12 else ''}. "
                       f"{fix}, or pass --partial for a deliberate partial run")


def cmd_triage_prep(d: Path, force: bool, partial: bool = False) -> None:
    cfg = load_config(d, need=("question", "tools", "topics"))
    no_fill(d / "triage" / "INSTRUCTIONS.md")
    if not partial:
        refuse_unfinished("planned searches not run yet", missing_searches(d), "Run `searches` first")
        newest = max((f.stat().st_mtime for f in (d / "searches").glob("*.json")), default=0)
        if not (d / "posts.jsonl").exists() or (d / "posts.jsonl").stat().st_mtime < newest:
            raise Problems("posts.jsonl is missing or older than the searches: run `posts` first")
    tc = cfg["triage"]
    out = d / "triage" / "in"
    if list(out.glob("b*.md")) and not force:
        print(f"{out}: batches already there (agents may be using them); --force to rewrite")
        return
    cap = tc["body_chars"]

    def render(p: dict) -> str:
        body = (p.get("body") or "").strip()
        shown = body[:cap].rstrip() + (f" […cut; full body is {len(body):,} characters]" if len(body) > cap else "")
        quoted = "\n".join("> " + line for line in shown.splitlines()) if shown else "> (no body text)"
        link = f"\nLinks to: {p['link']}" if p.get("link") else ""
        return (f"## {p['id']} · r/{p['subreddit']} · {p['created'][:10]} · {p['score']} points · "
                f"{p['num_comments']} comments\n**{p['title']}**{link}\n\n{quoted}\n")

    posts = read_jsonl(d / "posts.jsonl")
    pick = [p for p in posts if p["relevant"] and ((p["num_comments"] or 0) >= tc["min_comments"]
                                                   or len(p.get("body") or "") >= tc["min_body_chars"])]
    random.Random(tc["seed"]).shuffle(pick)
    calib, rest = pick[:tc["calibration"]], pick[tc["calibration"]:]
    out.mkdir(parents=True, exist_ok=True)
    if calib:
        write_text(out / "calibration.md", "# Calibration posts\n\n" + "\n".join(render(p) for p in calib))
    for i in range(tc["batches"]):
        chunk = rest[i::tc["batches"]]
        write_text(out / f"b{i + 1:02d}.md", f"# Batch b{i + 1:02d}: {len(chunk)} posts\n\n" + "\n".join(render(p) for p in chunk))
    print(f"{len(pick)} posts: {len(calib)} calibration + {len(rest)} in {tc['batches']} batches of ~{len(rest) // tc['batches']}; "
          f"the first {tc['pilots']} batches (the pilots) also label the calibration posts")


def _pilots(cfg: dict) -> set[str]:
    return {f"b{i + 1:02d}" for i in range(cfg["triage"]["pilots"])}


def check_triage_batch(d: Path, cfg: dict, name: str) -> tuple[list[dict], list[str]]:
    want = _post_heading_ids(d / "triage" / "in" / f"{name}.md")
    if not want:
        return [], [f"no input {name}.md"]
    if name in _pilots(cfg):
        want += _post_heading_ids(d / "triage" / "in" / "calibration.md")
    out = d / "triage" / "out" / f"{name}.jsonl"
    if not out.exists():
        return [], ["MISSING output"]
    topics, tools, claims = set(cfg["topics"]), set(cfg["tools"]), set(cfg["claims"])
    rows, problems = [], []
    for n, line in enumerate(out.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            problems.append(f"line {n} not JSON")
            continue
        if not isinstance(r, dict):
            problems.append(f"line {n} not a JSON object")
            continue
        bad = []
        if r.get("decision") not in DECISIONS:
            bad.append("decision")
        if r.get("priority") not in (1, 2, 3) or (r.get("decision") == "drop" and r.get("priority") != 3):
            bad.append("priority")
        if r.get("kind") not in KINDS:
            bad.append("kind")
        if r.get("where") not in WHERE:
            bad.append("where")
        for field_, allowed in (("topics", topics), ("tools", tools), ("claims", claims)):
            v = r.get(field_, [])
            if not isinstance(v, list) or not set(v) <= allowed:
                bad.append(field_)
        if bad:
            problems.append(f"{r.get('id')}: bad {','.join(bad)}")
        rows.append(r)
    got = Counter(r.get("id") for r in rows)
    problems += ([f"missing {i}" for i in want if i not in got] + [f"duplicate {i}" for i, c in got.items() if c > 1]
                 + [f"unknown {i}" for i in got if i not in want])
    return rows, problems


def cmd_triage_check(d: Path, names: list[str]) -> None:
    cfg = load_config(d)
    if names in ([], ["all"]):
        names = sorted(p.stem for p in (d / "triage" / "in").glob("b*.md"))
    calib = set(_post_heading_ids(d / "triage" / "in" / "calibration.md"))
    allrows, bad = {}, 0
    for name in names:
        rows, problems = check_triage_batch(d, cfg, name)
        allrows[name] = rows
        bad += bool(problems)
        want = len(_post_heading_ids(d / "triage" / "in" / f"{name}.md")) + (len(calib) if name in _pilots(cfg) else 0)
        print(f"{name}: {'OK' if not problems else 'PROBLEMS'} {len(rows)}/{want} rows"
              + (f"; {len(problems)} problems" if problems else ""))
        for p in problems[:10]:
            print("   ", p)
    main = [r for n in names for r in allrows[n] if r.get("id") not in calib]
    if main and len(names) > 1:
        print(f"\nDecisions ({len(main)} posts, calibration excluded):", dict(Counter(r.get("decision") for r in main)))
        print("Priority:", dict(sorted(Counter(r.get("priority") for r in main).items(), key=str)))
        print("Priority 1 by topic:", dict(Counter(t for r in main if r.get("priority") == 1 for t in r.get("topics", [])).most_common()))
    cal = defaultdict(list)
    for n in names:
        for r in allrows[n]:
            if r.get("id") in calib:
                cal[r["id"]].append((r.get("decision"), r.get("priority")))
    if cal:
        agree = sum(1 for v in cal.values() if len(set(v)) == 1)
        print(f"\nCalibration: {agree}/{len(cal)} posts labelled identically (decision and priority) by "
              f"{max(map(len, cal.values()))} agents")
        for i, v in cal.items():
            if len(set(v)) > 1:
                print("   ", i, v)
    if bad:
        raise Problems(f"{bad} of {len(names)} triage batches have problems: fix them and run triage-check again")


def resolve_labels(rows: list[tuple[str, dict]]) -> dict:
    """One label for a post several agents labelled (the calibration posts): the most common decision
    (on a tie: keep, then maybe), then that decision's most common priority (on a tie: the lower
    number, read sooner). The row kept is the first, in batch order, with that decision and priority,
    plus every agent's vote. (The first OpenClaw run kept the first pilot's label whatever the others said.)"""
    if len(rows) == 1:
        return {**rows[0][1], "batch": f"t/{rows[0][0]}"}
    decisions = Counter(r["decision"] for _, r in rows)
    decision = max(decisions, key=lambda x: (decisions[x], -DECISIONS.index(x)))
    prios = Counter(r["priority"] for _, r in rows if r["decision"] == decision)
    priority = max(prios, key=lambda x: (prios[x], -x))
    batch, row = next((b, r) for b, r in rows if r["decision"] == decision and r["priority"] == priority)
    return {**row, "batch": f"t/{batch}", "calibration_votes": [[r["decision"], r["priority"]] for _, r in rows]}


def cmd_shortlist(d: Path) -> None:
    cfg = load_config(d)
    names = sorted(p.stem for p in (d / "triage" / "in").glob("b*.md"))
    if not names:
        raise reddit.Fail("no triage batches: run `triage-prep` first", reddit.EXIT_USAGE)
    labels: dict[str, list] = defaultdict(list)
    bad = []
    for name in names:
        rows, problems = check_triage_batch(d, cfg, name)
        if problems:
            bad.append(name)
        for r in rows:
            labels[r["id"]].append((name, r))
    if bad:
        raise Problems(f"triage batches with problems: {' '.join(bad)}; run triage-check, fix them, then shortlist again")
    posts = {p["id"]: p for p in read_jsonl(d / "posts.jsonl")}
    merged = []
    for pid, rows in labels.items():
        p = posts[pid]
        merged.append({**resolve_labels(rows), **{k: p.get(k) for k in ("title", "subreddit", "created", "score",
                                                                        "num_comments", "permalink")}})
    merged.sort(key=lambda r: (r["priority"], -(r["num_comments"] or 0)))
    write_text(d / "triage" / "triage.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in merged))
    p1 = [r for r in merged if r["priority"] == 1]
    lines = ["# Priority-1 shortlist", "",
             f"{len(p1)} posts the triage agents judged most worth reading in full, most-commented first. "
             "Labels: `triage/triage.jsonl`.", "",
             "| Date | Subreddit | Comments | Tools | Topics | Claims | Post | What stood out |", "|---|---|---|---|---|---|---|---|"]
    for r in p1:
        lines.append(f"| {r['created'][:10]} | r/{r['subreddit']} | {r['num_comments']} | {', '.join(r['tools'])} | "
                     f"{', '.join(r['topics'])} | {' '.join(r['claims'])} | [{r['title'][:90]}]({r['permalink']}) | "
                     f"{r.get('note') or r.get('reason') or ''} |")
    write_text(d / "triage" / "shortlist.md", "\n".join(lines) + "\n")
    print(f"{len(merged)} posts labelled: priority {dict(sorted(Counter(r['priority'] for r in merged).items()))}; "
          f"shortlist of {len(p1)} -> {d / 'triage' / 'shortlist.md'}")


# --------------------------------------------------------------------------- reading

def render_thread(tid: str, t: dict, r: dict, skip_authors: set[str]) -> tuple[str, dict]:
    """One thread as compact markdown for a reader (every comment with its id, author, points, date
    and an OP marker; nesting by indentation), and its coverage row. Dropped: [removed]/[deleted]
    placeholders with no replies, and comments by the skip_authors (bots). Nothing else."""
    post, cs = t["post"], t["comments"]
    has_child = {c["parent"] for c in cs if c.get("parent")}
    op = post.get("author")
    lines = [f"## THREAD {tid} · r/{post['subreddit']} · posted {post['created'][:10]} · "
             f"{post.get('score')} points · Reddit shows {post.get('num_comments')} comments",
             f"**{post['title']}**", f"{post.get('permalink') or r['permalink']}"]
    if post.get("url") and "reddit.com" not in (post.get("url") or ""):
        lines.append(f"Links to: {post['url']}")
    for m in post.get("media") or []:
        lines.append(f"Image or media (not viewable here): {m}")
    lines += ["", f"[post · u/{op} · OP]", (post.get("body") or "(no body text)").strip(), "", "### Comments"]
    dropped_placeholders = dropped_bots = kept = 0
    for c in cs:
        if c["author"] in skip_authors:
            dropped_bots += 1
            continue
        if c["state"] != "normal" and c["id"] not in has_child:
            dropped_placeholders += 1
            continue
        kept += 1
        tag = [c["id"], f"u/{c['author']}", f"{c['score']} pts" if c.get("score") is not None else "? pts",
               (c.get("created") or "")[:10]]
        if c["author"] == op and c["state"] == "normal":
            tag.append("OP")
        text = "[" + c["state"] + "]" if c["state"] != "normal" else c["text"].strip()
        pad = "  " * c["depth"]
        lines.append(f"{pad}- [{' · '.join(tag)}] " + text.replace("\n", "\n" + pad + "  "))
    cov = t["coverage"]
    left = [s for s in t["left_stubs"] if s.get("why") != "removed"]
    images = len(post.get("media") or []) + sum(len(IMG.findall(c["text"])) for c in cs)
    row = {"thread": tid, "posted": post["created"][:10], "subreddit": post["subreddit"],
           "reddit_shows": post.get("num_comments"), "captured": len(cs), "removed": cov.get("removed"),
           "deleted": cov.get("deleted"), "placeholders_dropped": dropped_placeholders, "bot_comments_dropped": dropped_bots,
           "comments_given_to_reader": kept, "hidden_reply_links_left": len(left), "stopped": bool(cov.get("stopped")),
           "image_links_not_viewed": images, "permalink": post.get("permalink") or r["permalink"]}
    return "\n".join(lines) + "\n", row


def cmd_read_prep(d: Path, force: bool, partial: bool = False) -> None:
    cfg = load_config(d, need=("question", "topics"))
    no_fill(d / "read" / "INSTRUCTIONS.md")
    rc = cfg["read"]
    if not partial:
        refuse_unfinished("shortlisted threads still to fetch", [r["id"] for r in to_fetch(d, rc["priority"])],
                          "Run `fetch` first (threads it skipped as gone count as done)")
    out = d / "read" / "in"
    if list(out.glob("r*.md")) and not force:
        print(f"{out}: bundles already there (readers may be using them); --force to rewrite")
        return
    rows = [r for r in read_jsonl(d / "triage" / "triage.jsonl") if r["priority"] <= rc["priority"]]
    if not rows:
        raise reddit.Fail("no shortlisted threads: run `shortlist` (and `fetch`) first", reddit.EXIT_USAGE)
    skip = set(rc["skip_authors"])
    skipped = _skipped(d)
    rendered, coverage, missing = {}, [], []
    for r in rows:
        f = d / "threads" / f"{r['id']}.json"
        if not f.exists():
            missing.append({"thread": r["id"], "why": "skipped: " + skipped[r["id"]] if r["id"] in skipped else "not fetched",
                            "permalink": r.get("permalink")})
            continue
        rendered[r["id"]], row = render_thread(r["id"], json.loads(f.read_text()), r, skip)
        coverage.append(row)
    if not coverage:
        raise reddit.Fail("none of the shortlisted threads is fetched: run `fetch` first", reddit.EXIT_USAGE)
    with (d / "read" / "coverage.csv").open("w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(coverage[0].keys()))
        wr.writeheader()
        wr.writerows(coverage)
    write_text(d / "read" / "not_read.json", json.dumps(missing, indent=1))
    order = list(cfg["lanes"] or cfg["topics"])       # a thread goes to the first lane among its topics
    fallback = rc.get("fallback_lane") or (order[-1] if order else "other")
    got = [r for r in rows if r["id"] in rendered]

    def lane(r):
        return next((t for t in order if t in r.get("topics", [])), fallback)

    bundles, n = [], 0
    out.mkdir(parents=True, exist_ok=True)
    for name in order + ([fallback] if fallback not in order else []):
        members = sorted((r for r in got if lane(r) == name), key=lambda r: -len(rendered[r["id"]]))
        if not members:
            continue
        k = max(1, round(sum(len(rendered[r["id"]]) for r in members) / 4 / rc["target_tokens"]))
        packs, sizes = [[] for _ in range(k)], [0.0] * k
        for r in members:                                  # largest first into the lightest pack
            i = sizes.index(min(sizes))
            packs[i].append(r["id"])
            sizes[i] += len(rendered[r["id"]]) / 4
        for ids, size in zip(packs, sizes):
            n += 1
            bid = f"r{n:02d}"
            write_text(out / f"{bid}.md", f"# Reader bundle {bid}: {len(ids)} threads, mainly about {name}\n\n"
                       + "\n---\n\n".join(rendered[i] for i in ids))
            bundles.append({"bundle": bid, "lane": name, "threads": ids, "tokens": round(size)})
    write_text(d / "read" / "bundles.json", json.dumps(bundles, indent=1))
    for b in bundles:
        print(f"{b['bundle']} {b['lane']:17} {len(b['threads']):3} threads ~{b['tokens'] / 1000:.0f}K tokens")
    c = coverage
    print(f"{len(bundles)} bundles, {sum(len(b['threads']) for b in bundles)} threads, "
          f"~{sum(b['tokens'] for b in bundles) / 1e6:.2f}M tokens; {len(missing)} shortlisted threads not on disk "
          f"(read/not_read.json)")
    print(f"coverage: Reddit shows {sum(x['reddit_shows'] or 0 for x in c):,}, captured {sum(x['captured'] for x in c):,}, "
          f"given to readers {sum(x['comments_given_to_reader'] for x in c):,}; placeholders dropped "
          f"{sum(x['placeholders_dropped'] for x in c)}, bot comments dropped {sum(x['bot_comments_dropped'] for x in c)}, "
          f"image links not viewed {sum(x['image_links_not_viewed'] for x in c)}")


MIN_SUMMARY = 200    # bytes: anything shorter is a stub, not a summary


def summary_problem(path: Path, tid: str, link: str | None) -> str | None:
    if not path.exists():
        return "missing"
    text = path.read_text(errors="replace")
    if len(text.encode()) < MIN_SUMMARY:
        return "too short"
    if tid not in text and not (link and link in text):
        return "does not name the thread (its id or link)"
    return None


def cmd_read_check(d: Path, names: list[str]) -> None:
    bundles = {b["bundle"]: b for b in json.loads((d / "read" / "bundles.json").read_text())} \
        if (d / "read" / "bundles.json").exists() else {}
    if not bundles:
        raise reddit.Fail("no read/bundles.json: run `read-prep` first", reddit.EXIT_USAGE)
    if names in ([], ["all"]):
        names = list(bundles)
    unknown = [n for n in names if n not in bundles]
    if unknown:
        raise reddit.Fail(f"no such bundle: {' '.join(unknown)}", reddit.EXIT_USAGE)
    links = {r["thread"]: r["permalink"] for r in csv.DictReader((d / "read" / "coverage.csv").open())} \
        if (d / "read" / "coverage.csv").exists() else {}
    done = total = 0
    bad = []
    for bid in names:
        want = bundles[bid]["threads"]
        problems = {t: p for t in want if (p := summary_problem(d / "read" / "summaries" / bid / f"{t}.md", t, links.get(t)))}
        done += len(want) - len(problems)
        total += len(want)
        print(f"{bid}: {'OK' if not problems else 'NOT DONE'} {len(want) - len(problems)}/{len(want)} summaries"
              + ("; " + "; ".join(f"{t} {p}" for t, p in list(problems.items())[:8]) if problems else ""))
        if problems:
            bad.append(bid)
    if len(names) > 1:
        print(f"total: {done}/{total}")
    if bad:
        raise Problems(f"{len(bad)} bundles not finished: {' '.join(bad)}")


# --------------------------------------------------------------------------- drafting the answer

def _coverage_rows(d: Path) -> dict[str, dict]:
    f = d / "read" / "coverage.csv"
    return {r["thread"]: r for r in csv.DictReader(f.open())} if f.exists() else {}


def lanes_of(d: Path) -> dict[str, list[str]]:
    """lane -> its threads, in bundle order (from read/bundles.json)."""
    lanes: dict[str, list[str]] = {}
    for b in json.loads((d / "read" / "bundles.json").read_text()):
        lanes.setdefault(b["lane"], []).extend(b["threads"])
    return lanes


def lane_file(lane: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "-", lane).strip("-") or "lane"


def missing_summaries(d: Path) -> list[str]:
    if not (d / "read" / "bundles.json").exists():
        return []
    cov = _coverage_rows(d)
    return [f"{b['bundle']}/{t}" for b in json.loads((d / "read" / "bundles.json").read_text()) for t in b["threads"]
            if summary_problem(d / "read" / "summaries" / b["bundle"] / f"{t}.md", t, cov.get(t, {}).get("permalink"))]


def cmd_draft_prep(d: Path, force: bool, partial: bool = False) -> None:
    """Each lane's summaries in one file for its drafting agent: answer/in/<lane>.md, every summary
    under a heading with the thread's id, link, date and comment counts. Writes answer/lanes.json."""
    load_config(d, need=("question",))
    no_fill(d / "answer" / "INSTRUCTIONS.md")
    if not (d / "read" / "bundles.json").exists():
        raise reddit.Fail("no read/bundles.json: run `read-prep` first", reddit.EXIT_USAGE)
    if not partial:
        refuse_unfinished("summaries missing or unfinished", missing_summaries(d), "Finish the reading (`read-check all`)")
    out = d / "answer" / "in"
    if list(out.glob("*.md")) and not force:
        print(f"{out}: lane inputs already there (drafters may be using them); --force to rewrite")
        return
    cov = _coverage_rows(d)
    bundle_of = {t: b["bundle"] for b in json.loads((d / "read" / "bundles.json").read_text()) for t in b["threads"]}
    lanes = []
    for lane, tids in lanes_of(d).items():
        parts, have = [], 0
        for tid in tids:
            f = d / "read" / "summaries" / bundle_of[tid] / f"{tid}.md"
            if not f.exists():
                continue
            have += 1
            c = cov.get(tid, {})
            parts.append(f"## THREAD {tid} · {c.get('permalink', '')} · posted {c.get('posted', '?')} · "
                         f"Reddit shows {c.get('reddit_shows', '?')} comments\n\n{f.read_text().strip()}\n")
        name = lane_file(lane)
        text = f"# Lane {lane}: {have} thread summaries\n\n" + "\n---\n\n".join(parts)
        write_text(out / f"{name}.md", text)
        lanes.append({"lane": lane, "input": f"answer/in/{name}.md", "draft": f"answer/{name}.md",
                      "threads": [t for t in tids if (d / "read" / "summaries" / bundle_of[t] / f"{t}.md").exists()],
                      "tokens": round(len(text) / 4)})
        print(f"{name:20} {have:4} summaries ~{len(text) / 4000:.0f}K tokens -> {d / 'answer' / (name + '.md')}")
    write_text(d / "answer" / "lanes.json", json.dumps(lanes, indent=1))
    print(f"{len(lanes)} lanes; one drafting agent each")


VIEW_LINE = re.compile(r"^(Supported|Contradicted) by \((\d+)\):(.*)$")
LINK = re.compile(r"\]\((https?://[^)\s]+)\)")
THREAD_ID = re.compile(r"/comments/([a-z0-9]+)/")


def draft_problems(d: Path, lane: dict) -> list[str]:
    """What is wrong with a lane's draft, against the format in the drafting instructions."""
    path = d / lane["draft"]
    if not path.exists():
        return ["missing"]
    text = path.read_text(errors="replace")
    threads = set(lane["threads"])
    problems = [f"no '{h}' section" for h in ("## Views", "## Quotes", "## Not covered") if f"\n{h}" not in "\n" + text]
    views = text.split("\n## Views", 1)[-1].split("\n## ", 1)[0]
    blocks = [b for b in re.split(r"\n### ", "\n" + views)[1:]]
    if not blocks:
        problems.append("no views (### headings under ## Views)")
    for block in blocks:
        title = block.splitlines()[0].strip()[:50]
        seen = {"Supported": None, "Contradicted": None}
        for line in block.splitlines()[1:]:
            m = VIEW_LINE.match(line.strip())
            if not m:
                continue
            kind, n, rest = m.group(1), int(m.group(2)), m.group(3)
            ids = [THREAD_ID.search(u).group(1) if THREAD_ID.search(u) else u for u in LINK.findall(rest)]
            seen[kind] = len(ids)
            if n != len(ids):
                problems.append(f"'{title}': {kind.lower()} by ({n}) but {len(ids)} links listed")
            if len(set(ids)) != len(ids):
                problems.append(f"'{title}': a thread listed twice under {kind.lower()}")
            problems += [f"'{title}': links {i}, not a thread of this lane" for i in ids if i not in threads]
        for kind, got in seen.items():
            if got is None:
                problems.append(f"'{title}': no '{kind} by (N):' line")
        if seen["Supported"] == 0:
            problems.append(f"'{title}': no thread supports it")
    quotes = text.split("\n## Quotes", 1)[-1].split("\n## ", 1)[0] if "\n## Quotes" in text else ""
    for u in LINK.findall(quotes):
        m = re.search(r"/comments/([a-z0-9]+)/[^/]+/([a-z0-9]+)/?$", u)
        if not m or m.group(1) not in threads:
            problems.append(f"quote link {u[-60:]} is not a comment link in this lane's threads")
    return problems


def cmd_draft_check(d: Path, names: list[str]) -> None:
    lanes_path = d / "answer" / "lanes.json"
    if not lanes_path.exists():
        raise reddit.Fail("no answer/lanes.json: run `draft-prep` first", reddit.EXIT_USAGE)
    lanes = {lane_file(x["lane"]): x for x in json.loads(lanes_path.read_text())}
    if names in ([], ["all"]):
        names = list(lanes)
    unknown = [n for n in names if lane_file(n) not in lanes]
    if unknown:
        raise reddit.Fail(f"no such lane: {' '.join(unknown)} (lanes: {' '.join(lanes)})", reddit.EXIT_USAGE)
    bad = []
    for n in names:
        problems = draft_problems(d, lanes[lane_file(n)])
        print(f"{lane_file(n)}: {'OK' if not problems else 'PROBLEMS'}" + (f" ({len(problems)})" if problems else ""))
        for pr in problems[:10]:
            print("   ", pr)
        if problems:
            bad.append(lane_file(n))
    if bad:
        raise Problems(f"{len(bad)} lane drafts not finished or not well formed: {' '.join(bad)}")


# --------------------------------------------------------------------------- status

def _fills(d: Path) -> dict[str, int | None]:
    """[[FILL parts left in each file to fill in (None: not written yet)."""
    files = [Path("research.json"), Path("queries.tsv")] + [rel for _, rel in INSTRUCTION_FILES]
    return {str(rel): ((d / rel).read_text().count(FILL) if (d / rel).exists() else None) for rel in files}


def _pilot_agreement(d: Path) -> str | None:
    try:
        cfg = load_config(d)
    except reddit.Fail:
        return None
    calib = set(_post_heading_ids(d / "triage" / "in" / "calibration.md"))
    votes = defaultdict(list)
    for b in sorted(_pilots(cfg)):
        for r in read_jsonl(d / "triage" / "out" / f"{b}.jsonl") if (d / "triage" / "out" / f"{b}.jsonl").exists() else []:
            if r.get("id") in calib:
                votes[r["id"]].append((r.get("decision"), r.get("priority")))
    if not votes:
        return None
    same = sum(1 for v in votes.values() if len(set(v)) == 1)
    return f"{same}/{len(votes)} calibration posts labelled identically by {max(map(len, votes.values()))} pilot agents"


def stages(d: Path) -> list[tuple[str, bool, str]]:
    """Each stage: (name, done, what to do next if not)."""
    fills = _fills(d)
    planned = read_queries(d) if (d / "queries.tsv").exists() else []
    cfg_ok = fills["research.json"] == 0 and planned
    instr = all(fills[str(rel)] == 0 for _, rel in INSTRUCTION_FILES)
    miss = missing_searches(d) if planned else []
    newest = max((f.stat().st_mtime for f in (d / "searches").glob("*.json")), default=0)
    posts_ok = (d / "posts.jsonl").exists() and (d / "posts.jsonl").stat().st_mtime >= newest
    batches = sorted(p.stem for p in (d / "triage" / "in").glob("b*.md"))
    cfg = load_config(d) if (d / "research.json").exists() else None
    triage_ok = bool(batches) and cfg is not None and all(not check_triage_batch(d, cfg, b)[1] for b in batches)
    short_ok = (d / "triage" / "triage.jsonl").exists()
    fetch_left = to_fetch(d, cfg["read"]["priority"]) if short_ok and cfg else []
    read_ok = (d / "read" / "bundles.json").exists() and not missing_summaries(d)
    lanes = json.loads((d / "answer" / "lanes.json").read_text()) if (d / "answer" / "lanes.json").exists() else []
    drafts_ok = bool(lanes) and all(not draft_problems(d, x) for x in lanes)
    return [
        ("plan: research.json and queries.tsv filled in", bool(cfg_ok), "fill in research.json and queries.tsv"),
        ("plan: the three instructions written and filled in", instr, "run `instructions`, then fill in their [[FILL]] parts"),
        ("searches: every planned search run", bool(planned) and not miss, "run `searches --wait`"),
        ("posts: posts.jsonl merged from them", posts_ok, "run `posts`, then `measure`"),
        ("triage: every batch labelled and checked", triage_ok,
         "run `triage-prep`, then the triage agents, then `triage-check all`" if not batches else "run the triage agents for the batches `triage-check all` names"),
        ("shortlist: triage.jsonl and shortlist.md written", short_ok, "run `shortlist`"),
        ("fetch: every shortlisted thread fetched or skipped", short_ok and not fetch_left, "run `fetch --wait` (in the background)"),
        ("read: every bundle summarised", read_ok,
         "run `read-prep`, then the reading agents, then `read-check all`" if not (d / "read" / "bundles.json").exists()
         else "run the reading agents for the bundles `read-check all` names"),
        ("draft: every lane drafted and checked", drafts_ok,
         "run `draft-prep`, then the drafting agents, then `draft-check all`" if not lanes
         else "run the drafting agents for the lanes `draft-check all` names"),
        ("answer: answer.md written", (d / "answer.md").exists(), "write answer.md from the lane drafts and this status"),
    ]


def cmd_status(d: Path) -> None:
    """Every stage, done or not, and what is next; every count; and what is not covered."""
    out = []
    w = out.append
    st_list = stages(d)
    nxt = next(((name, todo) for name, done, todo in st_list if not done), None)
    for name, done, _ in st_list:
        w(f"[{'done' if done else 'to do'}] {name}")
    w("COMPLETE: every stage is done." if nxt is None else f"Next: {nxt[1]}  ({nxt[0].split(':')[0]})")
    unfilled = {k: v for k, v in _fills(d).items() if v}
    not_written = [k for k, v in _fills(d).items() if v is None and k.endswith("INSTRUCTIONS.md")]
    if unfilled:
        w("Unfilled [[FILL]] parts: " + ", ".join(f"{k} {v}" for k, v in unfilled.items()))
    if not_written:
        w("Instructions not written yet: " + ", ".join(not_written))
    w("")
    queries = read_queries(d) if (d / "queries.tsv").exists() else []
    done = [json.loads((d / "searches" / f"{q['id']}.json").read_text()) for q in queries
            if (d / "searches" / f"{q['id']}.json").exists()]
    errors = [s for s in done if s.get("note")]
    w(f"Searches: {len(done)} of {len(queries)} run" + (f"; {len(errors)} with a note (failed or incomplete): "
                                                         + ", ".join(f"{s['id']} ({s['note'][:60]})" for s in errors[:5])
                                                         if errors else ""))
    posts = read_jsonl(d / "posts.jsonl")
    w(f"Posts found: {len(posts):,}; relevant: {sum(p['relevant'] for p in posts):,}")
    tri = read_jsonl(d / "triage" / "triage.jsonl")
    batches = sorted((d / "triage" / "in").glob("b*.md"))
    outs = [b for b in batches if (d / "triage" / "out" / f"{b.stem}.jsonl").exists()]
    w(f"Triage: {len(outs)} of {len(batches)} batches labelled; {len(tri):,} posts in triage.jsonl, "
      f"priority {dict(sorted(Counter(r['priority'] for r in tri).items()))}")
    agreement = _pilot_agreement(d)
    if agreement:
        w(f"Pilot agreement: {agreement}")
    if tri:
        cfg = load_config(d)
        short = [r for r in tri if r["priority"] <= cfg["read"]["priority"]]
        on_disk = [r for r in short if (d / "threads" / f"{r['id']}.json").exists()]
        skipped = _skipped(d)
        w(f"Shortlisted (priority <= {cfg['read']['priority']}): {len(short):,}; fetched {len(on_disk):,}; "
          f"skipped {sum(1 for r in short if r['id'] in skipped)}; still to fetch "
          f"{len(short) - len(on_disk) - sum(1 for r in short if r['id'] in skipped)}")
        for r in [r for r in short if r["id"] in skipped][:10]:
            w(f"  - skipped {r['id']}: {skipped[r['id']][:100]} ({r.get('permalink')})")
    w(f"Threads on disk: {len(list((d / 'threads').glob('*.json'))):,}")
    if (d / "read" / "bundles.json").exists():
        bundles = json.loads((d / "read" / "bundles.json").read_text())
        links = {r["thread"]: r for r in csv.DictReader((d / "read" / "coverage.csv").open())} \
            if (d / "read" / "coverage.csv").exists() else {}
        todo = [(b["bundle"], t) for b in bundles for t in b["threads"]
                if summary_problem(d / "read" / "summaries" / b["bundle"] / f"{t}.md", t, links.get(t, {}).get("permalink"))]
        n = sum(len(b["threads"]) for b in bundles)
        w(f"Reading: {len(bundles)} bundles, {n} threads; summaries done {n - len(todo)}, not done {len(todo)}")
        if links:
            rows = list(links.values())
            w(f"Comments: Reddit shows {sum(int(r['reddit_shows'] or 0) for r in rows):,}, captured "
              f"{sum(int(r['captured']) for r in rows):,}, given to readers {sum(int(r['comments_given_to_reader']) for r in rows):,}; "
              f"threads with hidden-reply links left: {sum(1 for r in rows if int(r['hidden_reply_links_left']))}; "
              f"image links not viewed: {sum(int(r['image_links_not_viewed']) for r in rows)}")
        not_read = json.loads((d / "read" / "not_read.json").read_text()) if (d / "read" / "not_read.json").exists() else []
        if not_read:
            w(f"Shortlisted but not read: {len(not_read)}")
            for r in not_read[:10]:
                w(f"  - {r['thread']}: {r['why'][:100]} ({r.get('permalink')})")
    if (d / "answer" / "lanes.json").exists():
        lanes = json.loads((d / "answer" / "lanes.json").read_text())
        state = {lane_file(x["lane"]): ("OK" if not (p := draft_problems(d, x)) else p[0]) for x in lanes}
        w(f"Drafts: {sum(v == 'OK' for v in state.values())} of {len(lanes)} lanes drafted and well formed"
          + ("; " + "; ".join(f"{k}: {v}" for k, v in state.items() if v != "OK") if any(v != "OK" for v in state.values()) else ""))
    w(f"answer.md: {'written' if (d / 'answer.md').exists() else 'not written yet'}")
    print("\n".join(out))


# --------------------------------------------------------------------------- CLI

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="deep_research.py", description=__doc__.split("\n\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)

    def sub(name: str, help_: str) -> argparse.ArgumentParser:
        p = sp.add_parser(name, help=help_)
        p.add_argument("--dir", required=True, type=Path, help="the research folder")
        return p

    def network(p: argparse.ArgumentParser) -> None:
        p.add_argument("--gap", type=float, default=6.0, help="least seconds between Reddit page loads (default 6)")
        p.add_argument("--jitter", type=float, default=2.0, help="extra random seconds on top of --gap (default 2)")
        p.add_argument("--cap", type=int, default=90, help="most of Reddit's 100 requests per 10 minutes to use (default 90)")
        p.add_argument("--wait", action="store_true", help="when the allowance runs out, sleep until it resets and carry on")
        p.add_argument("--max-waits", type=int, default=12, help="most waits in one run with --wait (default 12)")
        p.add_argument("--fresh", action="store_true", help="ignore the page cache")

    sub("init", "create the research folder: research.json and queries.tsv to fill in")
    sub("instructions", "write the triage, reading and drafting instructions from research.json").add_argument(
        "--force", action="store_true", help="rewrite them; the old ones are kept as INSTRUCTIONS.md.bak-<time>")
    network(sub("searches", "run every search in queries.tsv not yet on disk"))
    sub("posts", "merge the searches into posts.jsonl")
    s = sub("sample", "fetch a stratified sample of threads, to measure from")
    network(s)
    s.add_argument("--per", type=int, help="threads per comment-count bucket (default: research.json)")
    s.add_argument("--max-fetches", type=int, default=30)
    sub("measure", "write stats.md")
    tp = sub("triage-prep", "write the triage batches")
    tp.add_argument("--force", action="store_true", help="rewrite batches already there")
    tp.add_argument("--partial", action="store_true", help="even though planned searches are unfinished")
    sub("triage-check", "check triage output").add_argument("batches", nargs="*", help="b01 b02 ... or all")
    sub("shortlist", "merge triage output into triage.jsonl and shortlist.md")
    f = sub("fetch", "fetch every shortlisted thread not yet on disk")
    network(f)
    f.add_argument("--priority", type=int, default=1, help="fetch this priority or better (default 1)")
    f.add_argument("--max-fetches", type=int, default=30, help="hidden-reply pages per thread (default 30)")
    f.add_argument("--retry-skipped", action="store_true", help="try threads skipped before (gone, private) again")
    rp = sub("read-prep", "write the reader bundles and coverage.csv")
    rp.add_argument("--force", action="store_true", help="rewrite bundles already there")
    rp.add_argument("--partial", action="store_true", help="even though shortlisted threads are still to fetch")
    sub("read-check", "check the summaries").add_argument("bundles", nargs="*", help="r01 r02 ... or all")
    dp = sub("draft-prep", "write each lane's summaries into one file for its drafting agent")
    dp.add_argument("--force", action="store_true", help="rewrite the lane inputs already there")
    dp.add_argument("--partial", action="store_true", help="even though summaries are missing")
    sub("draft-check", "check the lane drafts").add_argument("lanes", nargs="*", help="lane names, or all")
    sub("status", "every stage, done or not, what is next, and what is not covered")
    a = ap.parse_args(argv)
    d = a.dir.expanduser().resolve()
    if a.cmd != "init" and not d.is_dir():
        raise reddit.Fail(f"no research folder {d}: run `init --dir {d}` first", reddit.EXIT_USAGE)
    if a.cmd in ("searches", "sample", "fetch"):
        load_config(d)
        with pacing(a.gap, a.jitter, a.cap, a.wait, a.max_waits):
            if a.cmd == "searches":
                cmd_searches(d, a.fresh)
            elif a.cmd == "sample":
                cmd_sample(d, a.per or load_config(d)["sample"]["per"], a.fresh, a.max_fetches)
            else:
                cmd_fetch(d, a.priority, a.fresh, a.max_fetches, a.retry_skipped)
        return 0
    {"init": lambda: cmd_init(d), "instructions": lambda: cmd_instructions(d, a.force), "posts": lambda: cmd_posts(d),
     "measure": lambda: cmd_measure(d), "triage-prep": lambda: cmd_triage_prep(d, a.force, a.partial),
     "triage-check": lambda: cmd_triage_check(d, a.batches), "shortlist": lambda: cmd_shortlist(d),
     "read-prep": lambda: cmd_read_prep(d, a.force, a.partial), "read-check": lambda: cmd_read_check(d, a.bundles),
     "draft-prep": lambda: cmd_draft_prep(d, a.force, a.partial), "draft-check": lambda: cmd_draft_check(d, a.lanes),
     "status": lambda: cmd_status(d)}[a.cmd]()
    return 0


def run(argv: list[str] | None = None) -> int:
    """main() with every failure turned into its exit code, and a last stderr line saying what it means."""
    try:
        code = main(argv)
    except reddit.Fail as e:
        log(f"error: {e}")
        code = e.code
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else reddit.EXIT_USAGE)
    except KeyboardInterrupt:
        log("interrupted")
        code = 130
    except Exception as e:  # noqa: BLE001 - last line of defence: redacted, no traceback
        log(f"error: {type(e).__name__}: {reddit.redact(e)[:500]}")
        code = 1
    meaning = ("the files are unfinished or wrong: finish or fix what the message names, then run it again"
               if code == EXIT_CHECK
               else reddit.exit_meaning(code))
    log(f"exit {code}: {meaning}")
    return code


if __name__ == "__main__":
    sys.exit(run())
