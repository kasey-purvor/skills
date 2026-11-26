# What fills the extract, and what each alternative to the 900-character cut would cost.
import contextlib, glob, importlib.util, io, json, os, re, sys

SCRIPT = "/home/kasey/.claude/skills/session-wrap-up/scripts/extract-session.py"
FOLDER = "/home/kasey/.claude-work/projects/-home-kasey-dev-wsl-Cloud-assist-Org-assist/"
BIG = ["08cdeb45", "1f4a8e38", "202ac637", "37d8206e", "562846b1", "8915130f"]


def load():
    spec = importlib.util.spec_from_file_location("extract_session", SCRIPT)
    ex = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ex)
    return ex


def extract_len(ex, path):
    """Characters of the extract main() would write, with the module as configured."""
    out = "/tmp/claude-1000/-home-kasey-dev-wsl-Cloud-assist-Org-assist/1f4a8e38-6764-4e44-ae05-045211472719/scratchpad/uncut-replies/out/_v.md"
    sys.argv = ["x", "--file", path, "--out", out]
    with contextlib.redirect_stderr(io.StringIO()):
        ex.main()
    return len(open(out).read())


def tok(c):
    return int(c / 3.5)


print("## composition of the extract with whole replies (characters as rendered)")
for sid in BIG:
    path = glob.glob(FOLDER + sid + "*.jsonl")[0]
    ex = load(); ex.ASSIST_MAX = 10**9
    turns, meta = ex.parse_claude(path)
    turns, *_ = ex.received(turns)
    comp = {}
    for r, t, ts in turns:
        k = "USER" if r.startswith("USER") else r
        comp[k] = comp.get(k, 0) + len(ex.render([(r, t, ts)]))
    total_whole = extract_len(ex, path)
    sub = total_whole - sum(comp.values())
    parts = ", ".join(f"{k} {v*100//total_whole}%" for k, v in sorted(comp.items(), key=lambda x: -x[1]))
    print(f"{sid}: total {total_whole:,} chars ({tok(total_whole):,} tok): {parts}, subagent part+header {sub*100//total_whole}%")

print("\n## sizes in tokens under each variant")
print("session   now(900)  whole   lim2000 lim3000 lim4000  lastBeforeHuman  head600+tail1500  whole-noTools  whole-hint80")
for sid in BIG:
    path = glob.glob(FOLDER + sid + "*.jsonl")[0]
    res = []
    for lim in (900, 10**9, 2000, 3000, 4000):
        ex = load(); ex.ASSIST_MAX = lim
        res.append(tok(extract_len(ex, path)))
    # keep whole the agent's last text block before each human message, cut the others at 900
    ex = load()
    orig = ex.cut_assistant

    def cut_unanswered(turns, said, keep_final, ex=ex):
        answered = set()
        last = None
        for i, x in enumerate(turns):
            if x and x[0] == "CLAUDE":
                last = i
            elif x and x[0].startswith("USER") and last is not None:
                answered.add(last)
                last = None
        said = [(i, mid) for i, mid in said if i not in answered]
        return orig(turns, said, keep_final)
    ex.cut_assistant = cut_unanswered
    res.append(tok(extract_len(ex, path)))
    # head and tail
    ex = load()
    def trunc_ht(t, n):
        t = t.strip()
        if len(t) <= 600 + 1500 + 50:
            return t
        return t[:600] + f" …[{len(t) - 2100} chars cut]… " + t[-1500:]
    orig_cut = ex.cut_assistant
    def cut_ht(turns, said, keep_final, ex=ex):
        final = set()
        if keep_final and said:
            li, lid = said[-1]
            final = {i for i, mid in said if lid and mid == lid} | {li}
        for i, _ in said:
            if i not in final:
                r, t, ts = turns[i]
                turns[i] = (r, trunc_ht(t, 0), ts)
        return [x for x in turns if x]
    ex.cut_assistant = cut_ht
    res.append(tok(extract_len(ex, path)))
    # whole replies, no tool-call lines
    ex = load(); ex.ASSIST_MAX = 10**9
    r0 = ex.render
    ex.render = lambda turns, tools=True, r0=r0: r0(turns, tools=False)
    res.append(tok(extract_len(ex, path)))
    # whole replies, tool hints at 80
    ex = load(); ex.ASSIST_MAX = 10**9; ex.HINT_MAX = 80
    res.append(tok(extract_len(ex, path)))
    print(f"{sid}  " + "  ".join(f"{v:>7,}" for v in res))

print("\n## agent text blocks in the main session: length distribution (all six sessions)")
lens = []
for sid in BIG:
    ex = load(); ex.ASSIST_MAX = 10**9
    turns, _ = ex.parse_claude(glob.glob(FOLDER + sid + "*.jsonl")[0])
    lens += [len(t) for r, t, _ in turns if r == "CLAUDE"]
lens.sort()
n = len(lens)
pct = lambda p: lens[min(n - 1, int(p * n))]
print(f"blocks {n}; median {pct(.5)}; p75 {pct(.75)}; p90 {pct(.9)}; p95 {pct(.95)}; p99 {pct(.99)}; max {lens[-1]}; "
      f"over 900: {sum(1 for x in lens if x > 900)}; over 3000: {sum(1 for x in lens if x > 3000)}; over 6000: {sum(1 for x in lens if x > 6000)}")

print("\n## context of the running session at its last turn, and at its first (a fresh session's floor)")
for sid in BIG + ["bc61b5f3", "1249d4c5"]:
    ex = load()
    path = glob.glob(FOLDER + sid + "*.jsonl")[0]
    lines = open(path, errors="replace").read().split("\n")
    last = ex.last_usage(lines)
    first = None
    for line in lines:
        if '"usage"' in line:
            try:
                o = json.loads(line)
            except Exception:
                continue
            u = (o.get("message") or {}).get("usage")
            if o.get("type") == "assistant" and not o.get("isSidechain") and isinstance(u, dict):
                first = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
                if first:
                    break
    # peak over the session
    peak = 0
    for line in lines:
        if '"usage"' in line and '"assistant"' in line:
            try:
                o = json.loads(line)
            except Exception:
                continue
            u = (o.get("message") or {}).get("usage")
            if o.get("type") == "assistant" and not o.get("isSidechain") and isinstance(u, dict):
                peak = max(peak, sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")))
    print(f"{sid}: first {first}, last {last}, peak {peak}")
