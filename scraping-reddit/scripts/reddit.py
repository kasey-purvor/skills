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
"""Read and search Reddit logged in to Kasey's account, through Scrapfly.

    uv run reddit.py thread <id-or-url> [--sort best|top|new|controversial|old|qa] [--scores]
                                         [--max-fetches N] [--ids] [--verify] [--min-score N]
                                         [--wait] [--fresh] [--json] [-o FILE]
    uv run reddit.py search "<query>" [--sub NAME] [--sort relevance|top|new|comments]
                                      [--time hour|day|week|month|year|all] [--limit N] [--pages N]
                                      [--min-comments N] [--wait] [--fresh] [--json] [-o FILE]
    uv run reddit.py browse <community> [--sort hot|new|top|rising|controversial]
                                      [--time hour|day|week|month|year|all] [--limit N] [--pages N]
                                      [--min-comments N] [--wait] [--fresh] [--json] [-o FILE]
    uv run reddit.py communities "<query>" [--limit N] [--pages N] [--wait] [--fresh] [--json] [-o FILE]
    uv run reddit.py check [--fresh]
    uv run reddit.py login [--force]

Markdown (or JSON) goes to stdout, or to -o FILE; progress and errors go to stderr.
Exit codes: 0 ok, 2 usage or setup, 3 logged out (run `login`), 4 Scrapfly or Reddit
error, 5 login failed (tell Kasey), 6 partial: Reddit is limiting requests, or a fetch
failed part-way, so what was collected is written and the same command should be run again
after the time printed; it resumes from the page cache (~/.cache/scraping-reddit, 6 hours;
--fresh skips it). A logout part-way also writes what was collected, and exits 3. 7 the
output disagrees with Reddit's own data (--verify): tell Kasey. The last stderr line is
always "exit N: <meaning>".

The route and its pitfalls are explained in ../REFERENCE.md. In short: a Cloud Browser
session starts logged in from the vault's cookie items, is handed to the stateless Web
Scraping API (session=cb:<id>), and that fetches old.reddit.com as raw HTML at 1 credit
a page. Secrets (API key, vault key, password, cookie values) are never printed, logged,
written to disk or put in error messages.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import math
import os
import random
import re
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from email.utils import parsedate_to_datetime
from urllib.parse import quote, quote_plus, urlencode, urlparse

import requests
from bs4 import BeautifulSoup, NavigableString, Tag

SCRAPE_API = "https://api.scrapfly.io/scrape"
ACCOUNT_API = "https://api.scrapfly.io/account"
BROWSER_HOST = "https://browser.scrapfly.io"
BROWSER_WS = "wss://browser.scrapfly.io/"
CONF_DIR = Path.home() / ".config" / "agent-browser"
VAULT_FILE = CONF_DIR / "vault.json"
STATE_FILE = CONF_DIR / "reddit-scrape-session.json"
LOCK_FILE = CONF_DIR / "reddit-fetch.lock"
CACHE_DIR = Path.home() / ".cache" / "scraping-reddit"
CACHE_TTL = 6 * 3600   # seconds a cached page stays usable
RERUN_AFTER = 5        # minutes; the fallback when a 429 comes without Reddit's reset header
MAX_WAITS, MAX_WAIT = 2, 660   # --wait: at most 2 waits a run, none over 11 minutes
ALLOWANCE_RESERVE = 0          # requests of Reddit's allowance to leave for other sessions (deep_research.py sets it)
CLAUDE_PROFILE_JSON = Path.home() / ".claude-freelance" / ".claude.json"

OLD = "https://old.reddit.com"
WWW = "https://www.reddit.com"
LOGIN_URL = WWW + "/login/"
COOKIE_PREFIX = "reddit-cookie-"
MIN_GAP = 1.5          # seconds between Reddit fetches, enforced across processes
JITTER = 0.6           # extra random pause on top, so the rhythm is not mechanical

EXIT_USAGE, EXIT_LOGGED_OUT, EXIT_SCRAPFLY, EXIT_LOGIN_FAILED, EXIT_PARTIAL, EXIT_VERIFY = 2, 3, 4, 5, 6, 7

SORTS = {"best": "confidence", "top": "top", "new": "new", "controversial": "controversial", "old": "old", "qa": "qa"}
USER_MENU_JS = "() => !!document.querySelector('#expand-user-drawer-button, faceplate-dropdown-menu#user-drawer')"


# --------------------------------------------------------------------------- secrets, logging, errors

_SECRETS: list[str] = []


def _remember(secret: str | None) -> None:
    """Register a secret so redact() strips it (and its URL-encoded forms) from any output."""
    if secret and len(secret) >= 6 and secret not in _SECRETS:
        _SECRETS.append(secret)


def redact(text: object) -> str:
    out = str(text)
    for s in _SECRETS:
        for form in {s, quote(s, safe=""), quote_plus(s)}:
            out = out.replace(form, "<redacted>")
    return out


def log(*parts: object) -> None:
    print(redact(" ".join(str(p) for p in parts)), file=sys.stderr, flush=True)


class Fail(Exception):
    """An expected failure: a message for the caller and an exit code."""

    def __init__(self, message: str, code: int = EXIT_SCRAPFLY):
        super().__init__(message)
        self.code = code


class SessionGone(Exception):
    """Scrapfly no longer knows the scrape session."""


class Stopped(Fail):
    """The run sends Reddit nothing more: Reddit is rate limiting or blocking the account, a
    fetch failed, or the session was logged out part-way. Commands still write what they
    collected; they exit 3 after a logout, else 6."""

    def __init__(self, reason: str, detail: str, saved: str | None = None, after_ts: float | None = None):
        self.reason = reason    # rate limited | blocked | fetch error | logged out
        self.detail = detail
        self.saved = saved      # where the page that stopped the run was kept, if it was
        # when to run again: Reddit's own reset time when a response gave it, else 5 minutes on
        self.after_ts = after_ts if after_ts is not None else time.time() + RERUN_AFTER * 60
        self.after = clock(self.after_ts)
        super().__init__(f"{self.advice()} ({detail})" + (f"; the page Reddit sent is saved at {saved}" if saved else ""),
                         EXIT_LOGGED_OUT if reason == "logged out" else EXIT_PARTIAL)

    def advice(self) -> str:
        if self.reason == "logged out":
            return "Reddit logged the session out part-way: run `reddit.py login`, then the same command again"
        if self.reason == "fetch error":
            return f"A page could not be fetched (Scrapfly or Reddit error); run the same command again after {self.after}"
        return f"Reddit is limiting requests; run the same command again after {self.after}"

    def summary(self) -> dict:
        return {"reason": self.reason, "detail": self.detail, "rerun_after": self.after, "advice": self.advice(),
                "exit": self.code, "saved_page": self.saved}


def clock(ts: float) -> str:
    """Local HH:MM of the first whole minute at or after `ts`, so "after HH:MM" is never early."""
    return datetime.fromtimestamp(math.ceil(ts / 60) * 60).strftime("%H:%M")


# --------------------------------------------------------------------------- keys and local state

@lru_cache(maxsize=1)
def api_key() -> str:
    key = os.environ.get("SCRAPFLY_API_KEY")
    if not key:
        try:
            key = json.loads(CLAUDE_PROFILE_JSON.read_text())["mcpServers"]["scrapfly-scrape"]["env"]["SCRAPFLY_API_KEY"]
        except (OSError, ValueError, KeyError, TypeError):
            key = None
    if not key:
        raise Fail("no Scrapfly API key: set SCRAPFLY_API_KEY, or add it to the scrapfly-scrape MCP server "
                   f"in {CLAUDE_PROFILE_JSON}", EXIT_USAGE)
    _remember(key)
    return key


@lru_cache(maxsize=1)
def vault() -> dict:
    try:
        v = json.loads(VAULT_FILE.read_text())
    except (OSError, ValueError):
        raise Fail(f"no readable vault record at {VAULT_FILE} (expects {{id, name, key}})", EXIT_USAGE) from None
    if not all(v.get(k) for k in ("id", "name", "key")):
        raise Fail(f"{VAULT_FILE} must hold id, name and key", EXIT_USAGE)
    _remember(v["key"])
    return v


def _write_private(path: Path, data: dict) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(data, f)
    os.replace(tmp, path)
    os.chmod(path, 0o600)


def load_state() -> dict | None:
    try:
        st = json.loads(STATE_FILE.read_text())
        return st if st.get("id") else None
    except (OSError, ValueError):
        return None


def save_state(st: dict) -> None:
    _write_private(STATE_FILE, st)


def clear_state() -> None:
    with contextlib.suppress(FileNotFoundError):
        STATE_FILE.unlink()


@contextlib.contextmanager
def reddit_turn():
    """One request to Reddit at a time, across every process on this machine, at least
    MIN_GAP (+ jitter) seconds after the previous one ended."""
    CONF_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(LOCK_FILE, os.O_RDWR | os.O_CREAT, 0o600)
    with os.fdopen(fd, "r+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            f.seek(0)
            try:
                last = float(f.read().strip() or 0)
            except ValueError:
                last = 0.0
            wait = last + MIN_GAP + random.uniform(0, JITTER) - time.time()
            if wait > 0:
                time.sleep(wait)
            yield
        finally:
            f.seek(0)
            f.truncate()
            f.write(str(time.time()))
            f.flush()
            fcntl.flock(f, fcntl.LOCK_UN)


# --------------------------------------------------------------------------- page cache
# Pages that passed their validity check (logged in, genuine content) are kept for
# CACHE_TTL, so rerunning a command after a rate limit fetches only what is missing.
# Plain files, one per URL; no locking: a write is atomic and a lost race costs one fetch.

# old Reddit's per-session form token (modhash, also the forms' "uh" field) and per-account vote token
TOKENS = re.compile(r'("modhash":\s*"|name="uh" value="|"vote_hash":\s*")[^"]*')


def _cache_file(url: str) -> Path:
    return CACHE_DIR / (hashlib.sha256(url.encode()).hexdigest()[:40] + ".json")


def cache_get(url: str) -> Fetched | None:
    """The cached copy of `url` if it is younger than CACHE_TTL."""
    path = _cache_file(url)
    try:
        if time.time() - path.stat().st_mtime > CACHE_TTL:
            return None
        d = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or d.get("url") != url or not d.get("html"):
        return None
    return Fetched(d["html"], d.get("final_url") or url, int(d.get("status") or 200), 0, cached=True,
                   fetched_at=float(d.get("served_at") or d.get("saved") or path.stat().st_mtime))


def cache_put(url: str, f: Fetched) -> None:
    """Keep a page that passed its validity check (callers decide). The modhash and vote_hash
    tokens are blanked first; the account's username and id stay, as on every logged-in page."""
    if f.cached:
        return
    try:
        _write_private(_cache_file(url), {"url": url, "final_url": f.url, "status": f.status,
                                          "saved": int(time.time()), "served_at": f.fetched_at or None,
                                          "html": TOKENS.sub(r"\1", f.html)})
        os.chmod(CACHE_DIR, 0o700)
    except OSError as e:
        log(f"could not cache a page ({type(e).__name__}); carrying on")


def cache_prune() -> None:
    """Delete cache files past their expiry."""
    with contextlib.suppress(OSError):
        for path in CACHE_DIR.iterdir():
            with contextlib.suppress(OSError):
                if time.time() - path.stat().st_mtime > CACHE_TTL:
                    path.unlink()


REFUSED_KEEP = 10      # pages kept in CACHE_DIR/refused, newest first


def _is_login_page(f: Fetched) -> bool:
    return "/login" in f.url.lower() or bool(re.search(r"""(type|name)\s*=\s*["']?password""", f.html, re.I))


def keep_refused(f: Fetched, label: str) -> str | None:
    """Keep a copy of a page the script stopped on or did not recognise, so a fix can start
    from evidence: CACHE_DIR/refused/<UTC time>-<label>-<id>.html, tokens blanked as in the
    cache, newest REFUSED_KEEP only. Never a login page. Returns the path, also logged."""
    if not f.html.strip() or _is_login_page(f):
        return None
    folder = CACHE_DIR / "refused"
    m = re.search(r"/comments/([a-z0-9]+)(?:/[A-Za-z0-9_]+/([a-z0-9]+)/)?", f.url)   # the comment id, else the thread's
    short = (m.group(2) or m.group(1)) if m else hashlib.sha256(f.url.encode()).hexdigest()[:8]
    path = folder / f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{re.sub(r'[^a-z0-9]+', '-', label.lower()).strip('-')}-{short}.html"
    try:
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        os.chmod(folder, 0o700)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(TOKENS.sub(r"\1", f.html))
        os.chmod(path, 0o600)
        for old in sorted(folder.glob("*.html"), key=lambda p: p.stat().st_mtime_ns)[:-REFUSED_KEEP]:
            old.unlink()
    except OSError as e:
        log(f"could not save the page Reddit sent ({type(e).__name__})")
        return None
    LEDGER.saved.append(str(path))
    log(f"saved the page Reddit sent ({label}) to {path}")
    return str(path)


# --------------------------------------------------------------------------- Scrapfly: cost ledger, scraping

@dataclass
class Ledger:
    credits: int = 0
    fetches: int = 0
    cached: int = 0                   # pages served from the page cache, at 0 credits
    new_sessions: int = 0
    stopped: Stopped | None = None    # set once Reddit limits or blocks: no more Reddit requests this run
    saved: list[str] = field(default_factory=list)  # unrecognised pages kept by keep_refused
    allowance: dict | None = None     # Reddit's counters from the last response: remaining, used, reset_at
    may_wait: bool = False            # --wait: sleep through a used-up allowance or a 429 instead of stopping
    waits: int = 0
    final_note: str = ""              # what the last stderr line adds to "exit 0" (an INCOMPLETE output)
    reddit_requests: int = 0          # of Reddit's allowance this run used (a redirect counts as a second)
    t0: float = field(default_factory=time.time)

    def seconds(self) -> float:
        return round(time.time() - self.t0, 1)


LEDGER = Ledger()


@dataclass
class Fetched:
    html: str
    url: str           # final URL after redirects
    status: int        # Reddit's HTTP status
    credits: int
    cached: bool = False
    fetched_at: float = 0.0   # when Reddit served it (from the cache: when it was saved); 0 if unknown


def stop_run(reason: str, detail: str, saved: str | None = None, after_ts: float | None = None) -> Stopped:
    """Note that this run must send Reddit nothing more, and return the exception to raise."""
    if LEDGER.stopped is None:
        LEDGER.stopped = Stopped(reason, detail, saved, after_ts)
        log(f"stopping: {LEDGER.stopped}")
    return LEDGER.stopped


def _note_allowance(res: dict) -> dict | None:
    """Keep Reddit's rate-limit counters from one response (Scrapfly's result.response_headers):
    x-ratelimit-remaining, -used and -reset (seconds). Reddit allows the account 100 requests per
    10 minutes, in blocks aligned to the clock. Returns this response's counters, if it had them."""
    hdrs = res.get("response_headers")
    hdrs = {str(k).lower(): v for k, v in hdrs.items()} if isinstance(hdrs, dict) else {}

    def num(name: str) -> float | None:
        v = hdrs.get(name)
        v = v[0] if isinstance(v, list) and v else v
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    remaining, used, reset = num("x-ratelimit-remaining"), num("x-ratelimit-used"), num("x-ratelimit-reset")
    if remaining is None or reset is None or not 0 <= reset <= 600:   # a block is 10 minutes: anything else is no header
        return None
    LEDGER.allowance = {"remaining": remaining, "used": used, "reset_at": time.time() + reset}
    return LEDGER.allowance


def _reddit_date(res: dict) -> float | None:
    """When Reddit served a response, from its own `date` header (so --verify does not depend on
    this machine's clock), or None if the header is missing or unreadable."""
    hdrs = res.get("response_headers")
    hdrs = {str(k).lower(): v for k, v in hdrs.items()} if isinstance(hdrs, dict) else {}
    v = hdrs.get("date")
    v = v[0] if isinstance(v, list) and v else v
    try:
        return parsedate_to_datetime(str(v)).timestamp() if v else None
    except (TypeError, ValueError, IndexError):
        return None


def _count_reddit_requests(url: str, final: str, before: dict | None, now: dict | None) -> None:
    """Add what one fetch used of Reddit's allowance: Reddit's own count when this run has the
    previous response from the same 10-minute block (1, or 2 if Reddit redirected the address);
    otherwise 2 for a redirect and 1 for none, which is what the counter shows (measured)."""
    n = 2 if urlparse(final).path.rstrip("/") != urlparse(url).path.rstrip("/") else 1
    if (before and now and before.get("used") is not None and now.get("used") is not None
            and abs(before["reset_at"] - now["reset_at"]) < 10):
        d = round(now["used"] - before["used"])
        if d in (1, 2):                    # more would include another agent's requests
            n = d
    LEDGER.reddit_requests += n


def allowance_summary() -> dict | None:
    a = LEDGER.allowance
    if not a:
        return None
    total = (a["used"] + a["remaining"]) if a["used"] is not None else 100
    return {"remaining": int(a["remaining"]), "of": int(total), "resets": clock(a["reset_at"]),
            "used_by_command": LEDGER.reddit_requests}


def allowance_note() -> str:
    """'Reddit allowance: 63 of 100 requests left, resets 17:10', or '' before any response."""
    a = allowance_summary()
    return f"Reddit allowance: {a['remaining']} of {a['of']} requests left, resets {a['resets']}" if a else ""


def _wait_or_stop(reset_at: float | None, detail: str, page: Fetched | None = None) -> None:
    """Reddit's allowance is used up, or it answered 429. With --wait, sleep until the window resets
    (at most MAX_WAITS times a run, none longer than MAX_WAIT) and return so the caller carries on;
    otherwise stop the run, with Reddit's own reset time (5 minutes on if it gave none)."""
    resume = (reset_at if reset_at is not None else time.time() + RERUN_AFTER * 60) + 5
    seconds = resume - time.time()
    if LEDGER.may_wait and LEDGER.waits < MAX_WAITS and seconds <= MAX_WAIT:
        LEDGER.waits += 1
        log(f"{detail}; --wait: sleeping {max(0, round(seconds))}s, until about {clock(resume)} "
            f"(wait {LEDGER.waits} of {MAX_WAITS})")
        time.sleep(max(0.0, seconds))
        LEDGER.allowance = None          # a new window: the next response gives the new counts
        log("--wait: carrying on")
        return
    raise stop_run("rate limited", detail, keep_refused(page, "rate limited") if page else None, resume)


WHOA = "whoa there, pardner"  # Reddit's rate-limit page ("Too Many Requests")


def _is_whoa(html: str) -> bool:
    low = html[:20000].lower()
    return WHOA in low or "<title>too many requests" in low


def _scrapfly_error(r: requests.Response, body: dict) -> tuple[str, str]:
    res = body.get("result") or {}
    err = res.get("error") if isinstance(res.get("error"), dict) else {}
    code = body.get("code") or err.get("code") or ""
    msg = body.get("message") or err.get("message") or r.reason or ""
    return str(code), redact(str(msg))[:300]


def scrape(url: str, session_id: str) -> Fetched:
    """GET one page through the Web Scraping API with the browser's login (session=cb:<id>),
    raw HTML. Never use format=markdown/text: they drop everything inside <form>, which on
    old Reddit is every comment body.
    Trouble on Scrapfly's side (network errors, its throttling or concurrency limit, 5xx) is
    retried up to 3 times. A Reddit rate limit is not: it stops the run (Stopped, exit 6)."""
    if LEDGER.stopped:
        raise LEDGER.stopped
    params = {"key": api_key(), "url": url, "session": f"cb:{session_id}", "format": "raw"}
    last_err = ""
    attempt = 0
    while attempt < 3:
        a = LEDGER.allowance
        if a and a["remaining"] < 1 + ALLOWANCE_RESERVE and time.time() < a["reset_at"]:  # refused, or into the reserve
            _wait_or_stop(a["reset_at"], f"rate limited: Reddit's allowance is used up ({allowance_note()}"
                          + (f"; {ALLOWANCE_RESERVE} kept for other sessions" if ALLOWANCE_RESERVE else "") + ")")
        attempt += 1
        with reddit_turn():
            try:
                r = requests.get(SCRAPE_API, params=params, timeout=180)
            except requests.RequestException as e:
                last_err = f"network error talking to Scrapfly: {type(e).__name__}"
                log(last_err, "- retrying")
                time.sleep(3)
                continue
        cost = int(float(r.headers.get("X-Scrapfly-Api-Cost") or 0))
        LEDGER.credits += cost
        LEDGER.fetches += 1
        try:
            body = r.json()
        except ValueError:
            body = {}
        res = body.get("result") or {}
        code, msg = _scrapfly_error(r, body)
        upstream = int(res.get("status_code") or 0)
        content = res.get("content") or ""
        if res.get("format") in ("clob", "blob") and content.startswith("http"):
            content = requests.get(content, params={"key": api_key()}, timeout=120).text
        before = LEDGER.allowance
        counters = _note_allowance(res)
        if upstream:                       # it reached Reddit
            _count_reddit_requests(url, res.get("url") or url, before, counters)
        if upstream == 429 or ((upstream >= 400 or r.status_code >= 300) and _is_whoa(content)):
            _wait_or_stop(counters["reset_at"] if counters else None,
                          f"rate limited: Reddit status {upstream or r.status_code}",
                          Fetched(content, res.get("url") or url, upstream, cost))
            attempt -= 1                     # waited: the same request again, not a Scrapfly retry
            continue
        if r.status_code < 300 and content and upstream < 400:
            return Fetched(content, res.get("url") or url, upstream, cost, fetched_at=_reddit_date(res) or time.time())
        if "SESSION" in code.upper() and "CONCURRENT" not in code.upper():
            raise SessionGone(f"{code} {msg}")
        if "THROTTLE" in code or "CONCURRENT" in code or r.status_code >= 500 or r.status_code == 429:
            last_err = f"{code or r.status_code} (Reddit status {upstream or '-'}) {msg}".strip()
            log(f"Scrapfly busy: {last_err}; waiting 4s and retrying")
            time.sleep(4)
            continue
        if upstream in (403, 404):  # Reddit's own answer: fetch_logged_in and the callers decide what it means
            return Fetched(content, res.get("url") or url, upstream, cost, fetched_at=_reddit_date(res) or time.time())
        raise Fail(f"Scrapfly could not fetch {url}: {code or r.status_code} (Reddit status {upstream or '-'}) {msg}")
    raise Fail(f"gave up on {url} after 3 tries: {last_err}")


def is_logged_in(html: str) -> bool:
    return 'action="https://old.reddit.com/logout"' in html or 'class="logout' in html


def login_redirect(f: Fetched) -> bool:
    """Reddit sent the request to its login page: the one unambiguous sign of a logged-out
    session (old Reddit adds reason=lor2). A page merely lacking the logout form is not one."""
    u = urlparse(f.url)
    return bool(re.match(r"/(account/)?login(/|$)", u.path)) or "reason=lor2" in u.query


def refusal(html: str) -> str | None:
    """'private', 'banned' or 'quarantine' when this is old Reddit's own page for a community
    the account cannot read (r2's interstitial templates), read from the interstitial image's
    own markup only: wording like "this community has been banned" also turns up in post
    titles and bodies. Normal pages carry an "archived" popup template with the same image
    class, so only these three names count."""
    m = re.search(r'class="interstitial-image"[^>]*interstitial-image-(private|banned|quarantine)\b', html)
    return m.group(1) if m else None


def age_gate(f: Fetched) -> bool:
    """Old Reddit's over-18 gate: an age-restricted community sends the account to /over18 until
    it opts in to adult content. The script never clicks through it."""
    return urlparse(f.url).path.rstrip("/") == "/over18"


def community_refusal(f: Fetched) -> str | None:
    """A key of COMMUNITY when old Reddit refuses the community, else None."""
    return "over18" if age_gate(f) else refusal(f.html)


def _limit_detail(f: Fetched) -> tuple[str, str]:
    """For a page that is neither logged in nor a login redirect: Reddit is rate limiting or
    blocking this account. Returns (reason, detail)."""
    if f.status == 429 or _is_whoa(f.html):
        return "rate limited", f"rate limited: Reddit status {f.status}, \"whoa there, pardner\" page"
    if "blocked by network security" in f.html[:20000].lower():
        return "blocked", f"blocked: Reddit status {f.status}, \"blocked by network security\""
    if f.status == 403:
        return "blocked", "refused (403) by a page that is not old Reddit's own: blocked, or a private community"
    return "blocked", f"blocked: Reddit status {f.status}, a page that is neither logged in nor a login redirect"


def account_credits() -> dict:
    try:
        r = requests.get(ACCOUNT_API, params={"key": api_key()}, timeout=30)
        u = r.json()["subscription"]["usage"]["scrape"]
        return {"used": u.get("current"), "remaining": u.get("remaining"), "limit": u.get("limit")}
    except Exception:  # noqa: BLE001 - informational only
        return {}


# --------------------------------------------------------------------------- Cloud Browser: cookie session

def _ws_url(**params: object) -> str:
    q: dict = {"api_key": api_key()}
    for k, v in params.items():
        if v is not None:
            q[k] = ("true" if v else "false") if isinstance(v, bool) else v
    return BROWSER_WS + "?" + urlencode(q)


def _stop_browser_session(sid: str) -> None:
    with contextlib.suppress(requests.RequestException):
        requests.post(f"{BROWSER_HOST}/session/{sid}/stop", params={"api_key": api_key()}, timeout=30)


def create_cookie_session() -> str:
    """Open a plain Cloud Browser session that loads the vault (whose cookie items log it in),
    confirm the login on www.reddit.com, then disconnect: with auto_close=true that is a
    graceful stop, after which the scraper can reuse the session as session=cb:<id>."""
    from playwright.sync_api import sync_playwright

    v = vault()
    sid = f"rdt{int(time.time())}{random.randint(100, 999)}"
    ws = _ws_url(vault=v["name"], vault_key=v["key"], proxy_pool="public_datacenter_pool", country="us", lang="en",
                 languages="en-US,en", session=sid, auto_close=True, timeout=1800, target_url=WWW,
                 block_images=True, block_fonts=True, block_media=True)
    log(f"opening a new logged-in session from the vault cookies ({sid})")
    t = time.time()
    with reddit_turn(), sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(ws, timeout=90000)
        try:
            ctx = browser.contexts[0]
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(WWW + "/", wait_until="domcontentloaded", timeout=120000)
            menu = False
            for _ in range(6):
                page.wait_for_timeout(2000)
                menu = page.evaluate(USER_MENU_JS)
                if menu:
                    break
            cookie = "reddit_session" in {c["name"] for c in ctx.cookies() if c["domain"].endswith("reddit.com")}
            title = page.title()
        finally:
            browser.close()
    _stop_browser_session(sid)
    LEDGER.new_sessions += 1
    log(f"session {sid}: reddit_session cookie {'present' if cookie else 'absent'}, user menu "
        f"{'shown' if menu else 'not shown'} ({round(time.time() - t, 1)}s)")
    if "too many requests" in title.lower() or "prove your humanity" in title.lower():
        raise stop_run("rate limited" if "too many" in title.lower() else "blocked",
                       f"Reddit challenged the new browser session ({title[:60]})")
    if not (cookie or menu):
        raise Fail("the vault's Reddit cookies no longer log in: run `reddit.py login`", EXIT_LOGGED_OUT)
    time.sleep(5)  # let Scrapfly persist the stopped session before the scraper picks it up
    save_state({"id": sid, "created": int(time.time()), "last_ok": None})
    return sid


def ensure_session(bad: str | None = None) -> str:
    """The saved scrape session, or a new one if there is none (or the saved one is `bad`).
    Double-checked under a lock so parallel callers do not each make a session."""
    st = load_state()
    if st and st["id"] != bad:
        return st["id"]
    CONF_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    with os.fdopen(os.open(CONF_DIR / "reddit-session.lock", os.O_RDWR | os.O_CREAT, 0o600), "r+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            st = load_state()
            if st and st["id"] != bad:
                return st["id"]
            clear_state()
            try:
                return create_cookie_session()
            except Fail:
                raise
            except Exception as e:  # noqa: BLE001 - e.g. Playwright timing out: a handled failure, not a crash
                raise Fail(f"could not open a new browser session ({type(e).__name__}: {redact(e)[:200]})") from None
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _mark_ok(sid: str) -> None:
    st = load_state()
    if st and st["id"] == sid:
        st["last_ok"] = int(time.time())
        save_state(st)


def fetch_logged_in(url: str, test=None, logged_out=None) -> Fetched:
    """Fetch an old.reddit.com page with the saved session, and sort the answer:
    - logged in (`test(html)`, default old Reddit's logout form): returned;
    - a 404, or old Reddit's own private/banned/quarantined page: returned for the caller to report;
    - logged out (`logged_out(f)`, default a login redirect), or Scrapfly forgot the session:
      one fresh session from the vault cookies, at most once per run, then exit 3;
    - anything else (a 429, "whoa there", a 403 block page): Reddit is limiting the account.
      The run stops (Stopped, exit 6); a new session is never made to get past a block."""
    if LEDGER.stopped:
        raise LEDGER.stopped
    test = test or is_logged_in
    logged_out = logged_out or login_redirect
    sid = ensure_session()
    for attempt in (1, 2):
        try:
            f = scrape(url, sid)
        except SessionGone as e:
            why = f"Scrapfly no longer has the scrape session ({e})"
        else:
            if test(f.html):
                _mark_ok(sid)
                return f
            if not logged_out(f):
                if f.status == 404 or community_refusal(f):
                    return f
                reason, detail = _limit_detail(f)
                raise stop_run(reason, detail,
                               keep_refused(f, "refused 403" if detail.startswith("refused (403)") else reason))
            why = "Reddit redirected the scrape session to its login page"
        if attempt == 2 or LEDGER.new_sessions:     # a fresh session was already made this run
            clear_state()
            if why.startswith("Scrapfly"):
                raise Fail(f"{why}, right after a new session was made")
            raise Fail("Reddit serves this session logged out even with fresh vault cookies: run `reddit.py login`",
                       EXIT_LOGGED_OUT)
        log(f"{why}; replacing it")
        sid = ensure_session(bad=sid)
    raise AssertionError("unreachable")


def get_page(url: str, fresh: bool = False, test=None, logged_out=None) -> Fetched:
    """A page from the page cache (0 credits) unless `fresh`, else from Reddit. Callers put
    what passes their validity check into the cache with cache_put()."""
    if not fresh:
        f = cache_get(url)
        if f is not None:
            LEDGER.cached += 1
            return f
    return fetch_logged_in(url, test, logged_out)


# --------------------------------------------------------------------------- HTML -> compact markdown

IMAGE_HOSTS = ("i.redd.it", "preview.redd.it", "i.imgur.com", "external-preview.redd.it")
IMAGE_EXT = re.compile(r"\.(png|jpe?g|gif|webp)(\?|$)", re.I)


def _abs(href: str) -> str:
    if href.startswith("//"):
        return "https:" + href
    if href.startswith("/"):
        return WWW + href
    return href.replace("https://old.reddit.com", WWW)


def _is_image(href: str) -> bool:
    host = urlparse(href).netloc.lower()
    return host in IMAGE_HOSTS or bool(IMAGE_EXT.search(urlparse(href).path))


def md(node: Tag) -> str:
    out: list[str] = []
    for n in node.children:
        if isinstance(n, NavigableString):
            out.append(str(n))
            continue
        if not isinstance(n, Tag):
            continue
        t = n.name
        if t == "a":
            href = n.get("href", "")
            text = md(n).strip()
            if not href or href.startswith("javascript:"):
                out.append(text)
            elif re.fullmatch(r"/?[ru]/[\w-]+/?", href) and text.lstrip("/").rstrip("/") == href.strip("/"):
                out.append(text)  # r/sub and u/name links: the text says it all
            else:
                full = _abs(href)
                if _is_image(full) and text in ("<image>", "image", "", full, href):
                    out.append(f"![image]({full})")
                elif text in (full, href, ""):
                    out.append(full)
                else:
                    out.append(f"[{text}]({full})")
        elif t == "img":
            out.append(f"![{n.get('alt', '')}]({_abs(n.get('src', ''))})")
        elif t == "pre":
            out.append("\n```\n" + n.get_text().rstrip("\n") + "\n```\n")
        elif t == "code":
            out.append("`" + n.get_text() + "`")
        elif t in ("strong", "b", "em", "i", "del", "s"):
            inner = md(n)
            mark = {"strong": "**", "b": "**", "em": "*", "i": "*", "del": "~~", "s": "~~"}[t]
            core = inner.strip()
            if core:
                lead = inner[: len(inner) - len(inner.lstrip())]
                trail = inner[len(inner.rstrip()):]
                out.append(f"{lead}{mark}{core}{mark}{trail}")
        elif t == "blockquote":
            out.append("\n" + "\n".join("> " + line for line in md(n).strip().split("\n")) + "\n")
        elif t == "ol":
            items = [md(li).strip() for li in n.find_all("li", recursive=False)]
            start = int(n["start"]) if str(n.get("start", "")).isdigit() else 1
            out.append("\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(items, start)) + "\n")
        elif t == "li":
            out.append("\n- " + md(n).strip())
        elif t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            out.append("\n" + "#" * int(t[1]) + " " + md(n).strip() + "\n")
        elif t in ("p", "div", "ul"):
            out.append("\n" + md(n).strip() + "\n")
        elif t == "br":
            out.append("\n")
        elif t == "hr":
            out.append("\n---\n")
        elif t == "table":
            rows = ["| " + " | ".join(c.get_text(" ", strip=True) for c in r.find_all(["td", "th"])) + " |"
                    for r in n.find_all("tr")]
            out.append("\n" + "\n".join(rows) + "\n")
        elif t == "span" and "md-spoiler-text" in (n.get("class") or []):
            out.append(">!" + md(n) + "!<")
        elif t in ("script", "style", "form", "input", "button"):
            continue
        else:
            out.append(md(n))
    return "".join(out)


def clean(s: str) -> str:
    s = "\n".join(line.rstrip() for line in s.split("\n"))
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


@dataclass
class Comment:
    id: str
    parent: str | None      # comment id, or None at the top of the page's tree
    author: str
    text: str
    state: str = "normal"   # normal | removed | deleted
    score: int | None = None
    created: str | None = None
    flags: list[str] = field(default_factory=list)


@dataclass
class Stub:
    kind: str               # "more" (load more comments) | "continue" (continue this thread)
    parent: str | None      # comment id the hidden replies hang under; None = the post
    count: int | None = None
    children: list[str] = field(default_factory=list)
    href: str = ""
    state: str = "left"     # left (replies still hidden) | fetched (replies now in the tree)
    found_on: str | None = None  # None = the thread page, else the comment whose permalink page showed it
    why: str = ""           # why it is left: rate limited | blocked | not found | unexpected page | fetch error |
                            # logged out (failures), removed (Reddit serves nothing), budget (--max-fetches ran out)
    outcomes: dict[str, str] = field(default_factory=dict)  # top-level "load more": why for each hidden id still left

    @property
    def key(self) -> tuple:
        return (self.kind, self.parent, tuple(self.children) if self.parent is None else ())


@dataclass
class Page:
    post: dict | None
    comments: list[Comment]
    stubs: list[Stub]
    logged_in: bool
    comment_area: bool = False


def _thing_id(thing: Tag) -> str:
    full = thing.get("data-fullname") or ""
    if full.startswith("t1_") and len(full) > 4:
        return full[3:]
    m = re.match(r"thing_t1_(\w+)", thing.get("id") or "")
    if m and m.group(1) != "_":
        return m.group(1)
    for div in thing.select(":scope > div.entry div.reportform"):
        for c in div.get("class") or []:
            if c.startswith("report-t1_") and len(c) > 10:
                return c[10:]
    return ""


def _parse_comment(thing: Tag, parent: str | None, n: int) -> Comment:
    cls = thing.get("class") or []
    entry = thing.find("div", class_="entry", recursive=False)
    body = entry.select_one("div.usertext-body div.md") if entry else None
    text = clean(md(body)) if body else ""
    author = thing.get("data-author") or "[deleted]"
    state = "normal"
    if text in ("[removed]", "[ Removed by Reddit ]", "[removed by moderator]") or (
            entry and entry.select_one(".tagline .removed")):
        state = "removed"
    elif text == "[deleted]" or ("deleted" in cls and not text):
        state = "deleted"
    score = None
    created = None
    flags = []
    if entry:
        sc = entry.select_one(".tagline span.score.unvoted")
        if sc and (sc.get("title") or "").lstrip("-").isdigit():
            score = int(sc["title"])
        tm = entry.select_one(".tagline time")
        created = tm.get("datetime") if tm else None
        a = entry.select_one(".tagline a.author")
        acls = (a.get("class") or []) if a else []
        if "submitter" in acls:
            flags.append("OP")
        if "moderator" in acls:
            flags.append("mod")
        if "admin" in acls:
            flags.append("admin")
    if "stickied" in cls:
        flags.append("pinned")
    if "collapsed" in cls and state == "normal":
        flags.append("collapsed")
    cid = _thing_id(thing) or f"anon{n}"
    return Comment(cid, parent, author, text, state, score, created, flags)


def _parse_stub(thing: Tag, parent: str | None, kind: str) -> Stub:
    stub = Stub(kind, parent)
    if kind == "continue":
        a = thing.select_one("span.deepthread a, a.deepthread")
        stub.href = a.get("href", "") if a else ""
        return stub
    a = thing.select_one("span.morecomments a")
    if a:
        m = re.search(r"\((\d+)\s+repl", a.get_text(" ", strip=True))
        stub.count = int(m.group(1)) if m else None
        # morechildren(this, link, sort, CHILDREN, ...): "c1:t1_a,t1_b" lists the hidden comments;
        # "d1:t1_x" only names the parent (whose permalink page shows them all)
        args = re.findall(r"'([^']*)'", a.get("onclick") or "")  # [link id, sort, CHILDREN, limit flag]
        m = re.fullmatch(r"(?:([cd])\d*:)?((?:t1_)?[a-z0-9]+(?:,(?:t1_)?[a-z0-9]+)*)", args[2]) if len(args) >= 3 else None
        if m and m.group(1) != "d":
            stub.children = [x.removeprefix("t1_") for x in m.group(2).split(",")]
    return stub


def _walk(table: Tag, parent: str | None, comments: list[Comment], stubs: list[Stub]) -> None:
    for thing in table.find_all("div", class_="thing", recursive=False):
        cls = thing.get("class") or []
        if "comment" in cls:
            c = _parse_comment(thing, parent, len(comments))
            comments.append(c)
            child = thing.find("div", class_="child", recursive=False)
            sub = child.find("div", class_="sitetable", recursive=False) if child else None
            if sub:
                _walk(sub, c.id, comments, stubs)
        elif "morechildren" in cls:
            stubs.append(_parse_stub(thing, parent, "more"))
        elif "morerecursion" in cls:
            stubs.append(_parse_stub(thing, parent, "continue"))


def _post_media(thing: Tag, url: str) -> list[str]:
    media = [_abs(a["href"]) for a in thing.select("a.gallery-item-thumbnail-link[href]")]
    if not media and url and _is_image(url):
        media = [url]
    if not media:
        for img in thing.select("div.media-preview-content img.preview[src]"):
            media.append(_abs(img["src"]))
    seen: list[str] = []
    for m in media:
        if m not in seen:
            seen.append(m)
    return seen


def parse_page(html: str) -> Page:
    soup = BeautifulSoup(html, "lxml")
    post = None
    thing = soup.select_one("#siteTable > div.thing.link") or soup.select_one("div.content div.thing.link")
    if thing is not None:
        title = thing.select_one("a.title")
        url = thing.get("data-url") or ""
        permalink = _abs(thing.get("data-permalink") or "")
        body = thing.select_one("div.expando div.usertext-body div.md")
        ts = thing.get("data-timestamp")
        flair = thing.select_one("span.linkflairlabel")
        post = {
            "id": (thing.get("data-fullname") or "")[3:],
            "title": title.get_text(" ", strip=True) if title else (soup.title.get_text(strip=True) if soup.title else ""),
            "author": thing.get("data-author") or "[deleted]",
            "subreddit": thing.get("data-subreddit") or "",
            "score": int(thing["data-score"]) if (thing.get("data-score") or "").lstrip("-").isdigit() else None,
            "num_comments": int(thing["data-comments-count"]) if (thing.get("data-comments-count") or "").isdigit() else None,
            "created": datetime.fromtimestamp(int(ts) / 1000, timezone.utc).strftime("%Y-%m-%d") if (ts or "").isdigit() else None,
            "permalink": permalink,
            "url": "" if (not url or url.startswith("/r/") or "/comments/" in url or "/gallery/" in url) else _abs(url),
            "flair": (flair.get("title") or flair.get_text(strip=True)) if flair else "",
            "nsfw": thing.get("data-nsfw") == "true",
            "body": clean(md(body)) if body else "",
            "media": _post_media(thing, _abs(url) if url else ""),
        }
    comments: list[Comment] = []
    stubs: list[Stub] = []
    area = soup.select_one("div.commentarea")
    table = None
    if area is not None:
        table = area.select_one("div.sitetable.nestedlisting") or area.find("div", class_="sitetable")
    if table is not None:
        _walk(table, None, comments, stubs)
    return Page(post, comments, stubs, is_logged_in(html), area is not None)


# --------------------------------------------------------------------------- the merged comment tree

ROOT = "__post__"


class Tree:
    def __init__(self) -> None:
        self.nodes: dict[str, Comment] = {}
        self.kids: dict[str, list[str]] = {ROOT: []}

    def add(self, c: Comment, parent: str) -> bool:
        if c.id in self.nodes:
            return False
        if parent not in self.kids:
            parent = ROOT
        self.nodes[c.id] = c
        self.kids[parent].append(c.id)
        self.kids.setdefault(c.id, [])
        return True

    def merge(self, page: Page, attach: str) -> int:
        """Add the page's comments that are new. A comment at the top of the page's tree
        hangs under `attach` (the comment or post the fetched permalink belongs under)."""
        added = 0
        for c in page.comments:
            parent = c.parent if c.parent is not None else attach
            if c.id in self.nodes:
                continue
            c.parent = None if parent == ROOT else parent
            added += self.add(c, parent)
        return added

    def top(self, cid: str) -> str:
        """The top-level comment above `cid` (or `cid` itself)."""
        while cid in self.nodes and self.nodes[cid].parent is not None:
            cid = self.nodes[cid].parent
        return cid

    def walk(self):
        stack = [(cid, 0) for cid in reversed(self.kids[ROOT])]
        while stack:
            cid, depth = stack.pop()
            yield self.nodes[cid], depth
            stack.extend((k, depth + 1) for k in reversed(self.kids.get(cid, [])))


# --------------------------------------------------------------------------- thread command

def resolve_thread(arg: str) -> tuple[str, str | None]:
    """A thread id from an id or any reddit URL. Share links (/s/...) are followed once."""
    arg = arg.strip()
    if re.fullmatch(r"(t3_)?[a-z0-9]{5,10}", arg):
        return arg.removeprefix("t3_"), None
    m = re.search(r"/comments/([a-z0-9]{5,10})", arg) or re.search(r"redd\.it/([a-z0-9]{5,10})(?:[/?#]|$)", arg)
    if m:
        s = re.search(r"/r/([\w-]+)/comments/", arg)
        return m.group(1), (s.group(1) if s else None)
    if re.search(r"reddit\.com/r/[\w-]+/s/\w+", arg):
        f = scrape(arg if arg.startswith("http") else "https://" + arg, ensure_session())
        m = re.search(r"/comments/([a-z0-9]{5,10})", f.url) or re.search(
            r'<link rel="canonical" href="[^"]*/comments/([a-z0-9]{5,10})', f.html)
        if m:
            return m.group(1), None
    raise Fail(f"not a Reddit thread id or URL: {arg!r}", EXIT_USAGE)


def _permalink(sub: str, tid: str, cid: str, sort: str | None, slug: str = "_") -> str:
    """A comment's page. Give it the thread's real slug: Reddit counts the redirect from any other
    slug (or "_") as a second request against the allowance."""
    return f"{OLD}/r/{sub}/comments/{tid}/{slug}/{cid}/?limit=500" + (f"&sort={sort}" if sort else "")


SLUG = re.compile(r"/r/([A-Za-z0-9_]+)/comments/([a-z0-9]{5,10})/([A-Za-z0-9_]+)(?:/|$|\?|#)")


def thread_address(arg: str, tid: str) -> tuple[str, str] | None:
    """(community, slug) when `arg` is a thread link that carries its real slug, e.g. a permalink
    from search or browse results; None for a bare id, a short link or a "_" slug."""
    if not re.search(r"(^|[/.])reddit\.com/", arg):   # a link elsewhere does not tell Reddit's community and slug
        return None
    m = SLUG.search(arg)
    # "comment" is new Reddit's /comments/<id>/comment/<cid>/ form, not the thread's slug
    return (m.group(1), m.group(3)) if m and m.group(2) == tid and m.group(3) not in ("_", "comment") else None


def thread_main_url(tid: str, sort: str, address: tuple[str, str] | None = None) -> str:
    """The thread's main page. With its community and slug this is the address Reddit serves
    directly (1 request of the allowance); the short /comments/<id>/ form is redirected there,
    which Reddit counts as 2."""
    path = f"/r/{address[0]}/comments/{tid}/{address[1]}/" if address else f"/comments/{tid}/"
    return f"{OLD}{path}?limit=500" + ("" if sort == "confidence" else f"&sort={sort}")


def post_address(post: dict) -> tuple[str, str] | None:
    """(community, slug) from a parsed post's permalink."""
    m = SLUG.search(post.get("permalink") or "")
    return (m.group(1), m.group(3)) if m and m.group(2) == post.get("id") else None


COMMUNITY = {"private": "a private community: only approved members can read it",
             "banned": "a banned community",
             "quarantine": "a quarantined community the account has not opted in to",
             "over18": "an age-restricted community (over-18 gate): the account has not opted in to adult content"}


def _first_page_failure(tid: str, f: Fetched) -> Fail:
    """Why a thread's first page is not the thread. Blocks and rate limits never get here:
    fetch_logged_in stops the run on them."""
    kind = community_refusal(f)
    if kind:
        return Fail(f"thread {tid} is in {COMMUNITY[kind]} (Reddit status {f.status}); skip it")
    if f.status == 404:
        return Fail(f"thread {tid} not found (Reddit status 404): deleted, or a wrong id")
    if f.status == 403:
        saved = keep_refused(f, "refused 403")
        return Fail(f"thread {tid}: refused (403) by old Reddit's own logged-in page, with no reason given: "
                    "a private community, or a block; skip it" + (f" (the page is saved at {saved})" if saved else ""))
    saved = keep_refused(f, "unexpected page")
    return Fail(f"no thread found for {tid}: Reddit served an unexpected page (status {f.status})"
                + (f"; it is saved at {saved}" if saved else ""))


def _empty_single_comment_page(html: str) -> bool:
    """Old Reddit's page for a comment that no longer exists: "you are viewing a single comment's
    thread" (div.infobar) over a comment area that says "there doesn't seem to be anything here"
    (p.error). Both are page elements; comment text cannot produce them."""
    soup = BeautifulSoup(html, "lxml")
    text = lambda e: e.get_text(" ", strip=True).lower().replace("\u2019", "'")  # noqa: E731
    return (any("viewing a single comment" in text(d) for d in soup.select("div.infobar"))
            and any("there doesn't seem to be anything here" in text(e) for e in soup.select("p.error")))


def _comment_page_problem(f: Fetched, page: Page, tid: str, cid: str) -> str | None:
    """Why a permalink page fetched for comment `cid` is no use, or None when it is the genuine
    page: logged in, this thread's post, the comment area, and a comment tree rooted at `cid`
    alone (a permalink page has that one root; the thread's main page has many)."""
    if f.status == 404:
        return "not found"
    thread_page = bool(page.logged_in and page.post and page.post["id"] == tid and page.comment_area)
    if thread_page and not page.comments and _empty_single_comment_page(f.html):
        return "removed"     # the comment is gone: Reddit serves nothing for this link
    roots = [c.id for c in page.comments if c.parent is None]
    if not (thread_page and roots == [cid]):
        return "unexpected page"
    return None


def read_thread(arg: str, sort_name: str = "best", max_fetches: int = 30, fresh: bool = False) -> dict:
    tid, _ = resolve_thread(arg)
    sort = SORTS[sort_name]
    cache_prune()
    address = thread_address(arg, tid)
    url = thread_main_url(tid, sort, address)
    first = get_page(url, fresh)
    if first.status == 404 and address:  # a wrong community in the link gets a 404, not a redirect: the short form once
        log(f"{url} answered 404; trying the short form /comments/{tid}/ once")
        url = thread_main_url(tid, sort)
        first = get_page(url, fresh)
    page = parse_page(first.html)
    if not (page.logged_in and page.post and page.post["id"] == tid):
        raise _first_page_failure(tid, first)
    cache_put(url, first)
    sub = page.post["subreddit"]
    addr = post_address(page.post)
    slug = addr[1] if addr else "_"    # the real slug: hidden-reply pages then cost 1 request each, not 2
    if addr:
        sub = addr[0]
    tree = Tree()
    tree.merge(page, ROOT)
    stubs: dict[tuple, Stub] = {}      # every hidden-reply link seen, for the coverage header
    queue: list[Stub] = []
    fetched: set[str] = set()          # comment ids whose permalink page has been asked for
    failed: dict[str, str] = {}        # ... and why, for those whose page gave nothing

    def target_of(s: Stub) -> str | None:
        """Which comment's permalink page should reveal this stub's hidden replies. For a
        "load more" on the thread page, its top-level comment: one fetch then covers every
        stub in that subtree (same depth window). Otherwise the stub's own parent."""
        if s.kind == "more" and s.found_on is None and tree.top(s.parent) not in fetched:
            return tree.top(s.parent)
        return s.parent if s.parent not in fetched else None

    def covers(x: str, q: Stub) -> bool:
        if q.parent is None:
            return False
        return q.parent == x or (q.kind == "more" and q.found_on is None and tree.top(q.parent) == x)

    def absorb(x: str, sub_page: Page) -> None:
        """After merging x's page: stubs it covered are resolved unless the page still shows them."""
        seen = {st.key for st in sub_page.stubs}
        for q in [q for q in queue if covers(x, q)]:
            if q.key not in seen:
                q.state = "fetched"
                queue.remove(q)
            elif q.parent == x:                         # its own parent's page still hides them
                queue.remove(q)
        for st in sub_page.stubs:
            if st.key in stubs:
                continue
            st.found_on = x
            stubs[st.key] = st
            if not (st.kind == "more" and st.parent == x):
                queue.append(st)

    def load(cid: str) -> Page | None:
        """cid's permalink page if it is the genuine page; otherwise None, with the reason in
        failed[cid]. Once the run has stopped, only cached pages load. Anything that ends the
        run part-way (a limit, a block, a logout, a failed fetch) stops it here, so the
        comments already read are still written."""
        fetched.add(cid)
        u = _permalink(sub, tid, cid, None if sort == "confidence" else sort, slug)
        try:
            f = get_page(u, fresh)
        except Stopped as e:
            failed[cid] = e.reason
            return None
        except Fail as e:
            if e.code not in (EXIT_SCRAPFLY, EXIT_LOGGED_OUT):
                raise
            failed[cid] = stop_run("logged out" if e.code == EXIT_LOGGED_OUT else "fetch error", str(e)).reason
            return None
        except Exception as e:  # noqa: BLE001 - keep what was read rather than crash
            failed[cid] = stop_run("fetch error", f"{type(e).__name__}: {redact(e)[:200]}").reason
            return None
        if f.status >= 400 and f.status != 404:  # inside a thread just read, a 403 cannot be a private community
            failed[cid] = stop_run("blocked", f"blocked: Reddit status {f.status} on a page of a thread it had just served",
                                   keep_refused(f, "blocked")).reason
            return None
        sub_page = parse_page(f.html)
        why = _comment_page_problem(f, sub_page, tid, cid)
        if why:
            failed[cid] = why
            if why == "removed":                       # a recognised answer: cached, not saved, not a failure
                cache_put(u, f)
                log(f"replies under comment {cid}: removed, Reddit serves nothing for them")
                return None
            log(f"replies under comment {cid}: {why} (Reddit status {f.status}); left hidden")
            if why == "unexpected page":
                keep_refused(f, why)
            return None
        cache_put(u, f)
        return sub_page

    for st in page.stubs:
        stubs[st.key] = st
        queue.append(st)
    extra_fetches = 0                                  # pages asked for, cached or not, so a rerun covers the same ones
    while queue and extra_fetches < max_fetches:
        # biggest hidden batches first, so a limited --max-fetches recovers the most replies
        queue.sort(key=lambda x: -(x.count if x.count is not None else 2))
        s = queue.pop(0)
        if s.parent is None:                           # top-level stub: one permalink per hidden comment
            if not s.children:
                continue                               # no ids given: stays "left"
            todo = [cid for cid in s.children if cid not in tree.nodes]
            take = todo[: max_fetches - extra_fetches]
            outcomes: dict[str, str] = {}              # each hidden id that stays hidden, and why
            for cid in take:
                sub_page = load(cid)
                extra_fetches += 1
                if sub_page is None:
                    outcomes[cid] = failed[cid]
                    continue
                tree.merge(sub_page, ROOT)
                absorb(cid, sub_page)
            for cid in todo[len(take):]:               # never requested: the budget ran out
                outcomes[cid] = "budget"
            rest = [cid for cid in todo if cid in outcomes]
            if rest:                                   # the link stays, under its most serious outcome
                s.children, s.count, s.outcomes, s.why = rest, len(rest), outcomes, worst_why(outcomes.values())
            else:
                s.state = "fetched"
            continue
        x = target_of(s)
        if x is None:
            s.why = failed.get(s.parent, "")           # its pages were fetched and still hide it, or failed
            continue
        queue.append(s)                                # absorb() settles it with the others x covers
        sub_page = load(x)
        extra_fetches += 1
        if sub_page is None:                           # never "fetched": the stubs x covers stay hidden, with the reason
            for q in [q for q in queue if covers(x, q)]:
                if failed[x] == "removed" and q.parent != x:
                    continue    # x's empty page says nothing of links deeper down: they fall back to their own parent's page
                q.why = failed[x]
                queue.remove(q)
            continue
        tree.merge(sub_page, x)
        absorb(x, sub_page)
    for q in queue:                                    # the fetch budget ran out with these still waiting
        q.why = q.why or "budget"

    comments = list(tree.walk())
    left = [s for s in stubs.values() if s.state != "fetched"]
    not_loaded: dict[str, int] = {}                    # links left by a failed fetch, by reason
    for s in left:
        if s.why in FAILURES:
            not_loaded[s.why] = not_loaded.get(s.why, 0) + 1
    cov = {
        "reddit_count": page.post["num_comments"],
        "in_output": len(comments),
        "removed": sum(c.state == "removed" for c, _ in comments),
        "deleted": sum(c.state == "deleted" for c, _ in comments),
        "load_more_found": sum(s.kind == "more" for s in stubs.values()),
        "continue_found": sum(s.kind == "continue" for s in stubs.values()),
        "load_more_left": sum(s.kind == "more" for s in left),
        "continue_left": sum(s.kind == "continue" for s in left),
        "replies_behind_left_stubs": sum(s.count or 0 for s in left) or None,
        "fetches": LEDGER.fetches,
        "credits": LEDGER.credits,
        "new_browser_sessions": LEDGER.new_sessions,
        "seconds": LEDGER.seconds(),
        "sort": sort_name,
        "not_loaded": not_loaded,
        "replies_not_loaded": sum(_replies(s, lambda w: w in FAILURES) for s in left) or None,
        "cached": LEDGER.cached,
        "stopped": LEDGER.stopped.summary() if LEDGER.stopped else None,
        "saved_pages": list(LEDGER.saved),
        "removed_links": sum(s.why == "removed" for s in left),
        "replies_behind_unfetched": sum(_replies(s, lambda w: w != "removed") for s in left) or None,
        "budget_left": sum(s.why == "budget" for s in left),
        "max_fetches": max_fetches,
        "allowance": allowance_summary(),
        "verify": None,
        "page_time": first.fetched_at or None,   # when Reddit served the main page: its date header, kept with the cache entry
    }
    return {"post": page.post, "comments": comments, "left_stubs": left, "coverage": cov}


REASON_NOTES = {"not found": "not found (the parent comment was probably deleted)"}
WHY_ORDER = ("rate limited", "blocked", "fetch error", "logged out", "not found", "unexpected page", "budget", "removed", "")


def worst_why(reasons) -> str:
    """The most serious of several reasons a link's hidden ids stay hidden: a failure, then the
    budget, then "removed" (so a link is "removed" only when every id it lists came back empty)."""
    return min(reasons, key=lambda r: WHY_ORDER.index(r) if r in WHY_ORDER else 0, default="")


def _replies(s: Stub, keep) -> int:
    """Hidden replies behind a left link whose reason passes `keep`; per id for a top-level link."""
    if s.outcomes:
        return sum(1 for w in s.outcomes.values() if keep(w))
    return (s.count or 0) if keep(s.why) else 0
# reasons a hidden-reply link failed: these make the header INCOMPLETE. Not failures: "removed"
# (Reddit serves nothing for the link), "budget" (--max-fetches ran out) and "" (still hidden).
FAILURES = ("rate limited", "blocked", "not found", "unexpected page", "fetch error", "logged out")


def _saved_note(paths: list[str] | None) -> str:
    if not paths:
        return ""
    more = f" (and {len(paths) - 1} more in the same folder)" if len(paths) > 1 else ""
    return f" The page Reddit sent is saved at {paths[-1]}{more}."


def _allowance_text(a: dict | None) -> str:
    if not a:
        return ""
    used = a.get("used_by_command")
    return (f" Reddit allowance: {a['remaining']} of {a['of']} requests left, resets {a['resets']}"
            + (f"; this command used {used} Reddit request{'s' if used != 1 else ''}" if used else "") + ".")


def coverage_lines(cov: dict) -> list[str]:
    shown, n = cov["reddit_count"], cov["in_output"]
    found = cov["load_more_found"] + cov["continue_found"]
    left = cov["load_more_left"] + cov["continue_left"]
    removed_links = cov.get("removed_links") or 0
    unfetched = left - removed_links
    failed = cov.get("not_loaded") or {}
    stopped = cov.get("stopped")
    verify = cov.get("verify")
    lines = []
    if verify and verify["status"] == "failed":
        miss = verify["missing"]
        lines.append(f"> VERIFY FAILED: {len(miss)} of {verify['served']} comments on the main page in Reddit's data are "
                     f"missing from this output: {', '.join(miss[:10])}{', …' if len(miss) > 10 else ''}. Tell Kasey.")
    if failed or stopped:
        reps = cov.get("replies_not_loaded")
        line = (f"> INCOMPLETE: {sum(failed.values())} of {found} hidden-reply links not loaded"
                + (f" (~{reps} replies)" if reps else "") + ": "
                + ", ".join(f"{k} {REASON_NOTES.get(why, why)}" for why, k in failed.items()) + "."
                if failed else "> INCOMPLETE: the run stopped before it finished.")
        line += _saved_note(cov.get("saved_pages"))
        if stopped:
            line += f" Pages already read are cached, so a rerun fetches only what is missing. {stopped['advice']}."
        else:
            line += " Rerunning will not load these."
        lines.append(line)
    lines.append(f"> Coverage: Reddit shows {shown if shown is not None else '?'} comments; this output has {n}"
                 f" ({cov['removed']} removed and {cov['deleted']} deleted, kept as placeholders).")
    if found:
        parts = []
        if removed_links:
            parts.append(f"{removed_links} removed: Reddit serves nothing for them")
        if unfetched:
            behind = cov.get("replies_behind_unfetched", cov["replies_behind_left_stubs"])
            parts.append(f"{unfetched} left unfetched (~{behind or '?'} replies), marked in place")
        lines.append(f"> Expanded {found - left} of {found} hidden-reply links "
                     f"({cov['load_more_found']} \"load more comments\", {cov['continue_found']} \"continue this thread\"); "
                     + ("; ".join(parts) if parts else "none left") + ".")
    else:
        lines.append("> No hidden-reply links: Reddit served the whole tree in one page.")
    if cov.get("budget_left"):
        lines.append(f"> The fetch budget (--max-fetches {cov.get('max_fetches')}) left {cov['budget_left']} of these "
                     "unfetched. To load more, run the same command with a higher --max-fetches: about 1 credit each, "
                     "and pages already read come from the cache.")
    if shown is not None and shown > n:
        why = ("comments Reddit counts but serves to nobody (removed by moderators or the spam filter, "
               "or deleted without replies)")
        lines.append(f"> Gap of {shown - n}: " + (f"{why}. Not a capture failure." if not (unfetched or failed) else
                                                  f"partly the unfetched links above, the rest {why}."))
    if verify and verify["status"] == "ok":
        u = len(verify["unverified"])
        newer = (f" {verify['newer']} posted after the page was read are not counted." if verify.get("newer") else "")
        lines.append((f"> Verified the main page against Reddit's own data: all {verify['served']} comments on it are in "
                      f"this output." if not u else
                      f"> Verified the main page against Reddit's own data: {verify['served'] - u} of the "
                      f"{verify['served']} comments on it are in this output; the other {u} sit under hidden-reply links "
                      f"left unfetched (not verified).") + newer + " Hidden replies are not covered.")
    elif verify and verify["status"] == "not run":
        lines.append(f"> Not verified against Reddit's own data: {verify['why']}.")
    extra = ", plus ~15-20 for a new browser session" if cov["new_browser_sessions"] else ""
    if cov.get("cached"):
        extra += f", plus {cov['cached']} pages from the cache (0 credits)"
    lines.append(f"> Cost: {cov['credits']} credits over {cov['fetches']} fetches{extra}; {cov['seconds']}s; sort: {cov['sort']}."
                 + _allowance_text(cov.get("allowance")))
    return lines


def min_score_keep(comments: list, min_score: int, stubs=()) -> set[str]:
    """Ids of the comments --min-score shows: those with min_score or more points, the poster's,
    those whose score is hidden, those a left hidden-reply link hangs under (so every marker stays
    in place), and every parent above them."""
    by_id = {c.id: c for c, _ in comments}
    anchors = {s.parent for s in stubs if s.parent is not None}
    keep: set[str] = set()
    for c, _ in comments:
        if ((c.score is not None and c.score >= min_score) or "OP" in c.flags
                or (c.state == "normal" and c.score is None) or c.id in anchors):
            x = c
            while x is not None and x.id not in keep:
                keep.add(x.id)
                x = by_id.get(x.parent) if x.parent else None
    return keep


def render_thread(result: dict, scores: bool = False, ids: bool = False, min_score: int | None = None) -> str:
    p = result["post"]
    comments = result["comments"]
    out = coverage_lines(result["coverage"])
    if min_score is not None:              # an output filter: the full set was read, cached and verified
        scores = True
        keep = min_score_keep(comments, min_score, result["left_stubs"])
        out.append(f"> Showing {len(keep)} of {len(comments)} comments read: those with {min_score}+ points (or a hidden "
                   f"score), the poster's, those with hidden replies marked under them, and their parents; "
                   f"{len(comments) - len(keep)} left out.")
        comments = [(c, d) for c, d in comments if c.id in keep]
    if ids:
        out.append(f"> Each author is followed by the comment's id, as #id; a comment's link is "
                   f"{p['permalink'].rstrip('/')}/<id>/")
    out += ["", f"# {p['title']}"]
    meta = [f"r/{p['subreddit']}", f"u/{p['author']}"]
    if p["score"] is not None:
        meta.append(f"{p['score']} points")
    if p["num_comments"] is not None:
        meta.append(f"{p['num_comments']} comments")
    if p["created"]:
        meta.append(p["created"])
    if p["flair"]:
        meta.append(f"flair: {p['flair']}")
    if p["nsfw"]:
        meta.append("NSFW")
    out += [" · ".join(meta), p["permalink"]]
    if p["url"] and p["url"] not in p["media"]:
        out.append(f"link: {p['url']}")
    for m in p["media"]:
        out.append(f"![image]({m})")
    if p["body"]:
        out += ["", p["body"]]
    out += ["", "## Comments", ""]
    left_by_parent: dict[str | None, list[Stub]] = {}
    for s in result["left_stubs"]:
        left_by_parent.setdefault(s.parent, []).append(s)

    def stub_line(s: Stub, depth: int) -> str:
        ind = "  " * depth
        if s.outcomes and len(set(s.outcomes.values())) > 1:   # some ids removed, others not loaded
            gone = sum(w == "removed" for w in s.outcomes.values())
            return (f"{ind}- [{len(s.outcomes) - gone} more replies not loaded; "
                    f"{gone} replies removed: Reddit serves nothing for them]" if gone else
                    f"{ind}- [{len(s.outcomes)} more replies not loaded]")
        if s.why == "removed":
            return f"{ind}- [{str(s.count) + ' ' if s.count else ''}replies removed: Reddit serves nothing for them]"
        if s.kind == "continue":
            return f"{ind}- [deeper replies not loaded: {_abs(s.href) if s.href else 'continue this thread'}]"
        return f"{ind}- [{s.count or 'some'} more replies not loaded]"

    open_: list[tuple[str, int]] = []  # ancestors whose subtree is still being printed

    def close_to(depth: int) -> None:
        while open_ and open_[-1][1] >= depth:  # a subtree ends: mark what it still hides
            cid, d = open_.pop()
            out.extend(stub_line(s, d + 1) for s in left_by_parent.pop(cid, []))

    for c, depth in comments:
        close_to(depth)
        ind = "  " * depth
        tags = list(c.flags)
        if scores and c.score is not None:
            tags.insert(0, f"{c.score} pts")
        head = (f"{ind}- u/{c.author}" + (f" #{c.id}" if ids and not c.id.startswith("anon") else "")
                + (f" [{', '.join(tags)}]" if tags else ""))
        lines = (c.text or f"[{c.state}]").split("\n")
        if re.match(r"(>|```|- |\d+\. |\||#)", lines[0]):
            lines.insert(0, "")  # a quote, code block, list or table starts on its own line
        out.append(f"{head}:" + (f" {lines[0]}" if lines[0] else "") + "".join(f"\n{ind}  {line}" if line else "\n" for line in lines[1:]))
        open_.append((c.id, depth))
    close_to(0)
    for parent, ss in left_by_parent.items():  # top-level stubs, or under comments not in the output
        if min_score is None or parent is None:  # with --min-score, stubs under left-out comments go too
            out.extend(stub_line(s, 0) for s in ss)
    return "\n".join(out) + "\n"


def thread_json(result: dict, min_score: int | None = None) -> str:
    comments = result["comments"]
    cov = result["coverage"]
    if min_score is not None:
        keep = min_score_keep(comments, min_score, result["left_stubs"])
        comments = [(c, d) for c, d in comments if c.id in keep]
        cov = dict(cov, shown={"min_score": min_score, "comments": len(comments), "read": len(result["comments"])})
    return json.dumps({
        "post": result["post"],
        "comments": [dict(asdict(c), depth=d) for c, d in comments],
        "left_stubs": [asdict(s) for s in result["left_stubs"]],
        "coverage": cov,
    }, ensure_ascii=False, indent=1)


# --------------------------------------------------------------------------- --verify: Reddit's own JSON

def thread_json_url(tid: str, sort: str, address: tuple[str, str] | None = None) -> str:
    """Reddit's JSON for the thread, at the address it serves without a redirect when the community
    and slug are known (see REFERENCE.md for the measured costs)."""
    path = f"/r/{address[0]}/comments/{tid}/{address[1]}/.json" if address else f"/comments/{tid}.json"
    return f"{OLD}{path}?limit=500&raw_json=1" + ("" if sort == "confidence" else f"&sort={sort}")


def _thread_json_data(text: str, tid: str) -> list | None:
    """Reddit's JSON for a thread, [post listing, comment listing], or None if it is not that."""
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if not (isinstance(data, list) and len(data) == 2 and all(isinstance(x, dict) and x.get("kind") == "Listing" for x in data)):
        return None
    kids = (data[0].get("data") or {}).get("children") or []
    return data if kids and (kids[0].get("data") or {}).get("id") == tid else None


def _json_says_logged_out(listing_data: dict) -> bool:
    """A JSON listing whose data.modhash is there but empty: logged out (logged in it is a token)."""
    return "modhash" in listing_data and not listing_data["modhash"]


def _served_comments(listing: dict) -> tuple[dict[str, str | None], dict[str, float]]:
    """Every comment (kind t1) in Reddit's JSON for the thread's main page: id -> parent comment id
    (None under the post), and id -> created_utc. Like the HTML page, the JSON holds only the main
    page: hidden replies are "more" entries listing ids, which are not counted."""
    served: dict[str, str | None] = {}
    created: dict[str, float] = {}
    stack = list((listing.get("data") or {}).get("children") or [])
    while stack:
        k = stack.pop()
        if k.get("kind") != "t1":
            continue
        d = k.get("data") or {}
        parent = d.get("parent_id") or ""
        served[d.get("id")] = parent[3:] if parent.startswith("t1_") else None
        if isinstance(d.get("created_utc"), (int, float)):
            created[d.get("id")] = float(d["created_utc"])
        if isinstance(d.get("replies"), dict):
            stack.extend((d["replies"].get("data") or {}).get("children") or [])
    return served, created


def verify_thread(result: dict, fresh: bool = False) -> dict:
    """--verify: compare a read thread with Reddit's own JSON for its main page (same sort; 1 credit,
    or 0 from the cache). The JSON, like the page, holds only the main page, so hidden replies are
    not covered. Every comment in it must be in the output, except those created after the main
    page was read (from the cache, after a --wait, or during a long read). One missing under a
    hidden-reply link the output left unfetched is "not verified", not a failure. Sets
    result["coverage"]["verify"] and returns it."""
    cov = result["coverage"]
    tid = result["post"]["id"]
    sort = SORTS.get(cov["sort"], "confidence")
    url = thread_json_url(tid, sort, post_address(result["post"]))

    def logged_in(text: str) -> bool:   # Reddit's JSON not saying logged out; or old Reddit HTML with the logout form
        data = _thread_json_data(text, tid)
        return (not _json_says_logged_out(data[0].get("data") or {})) if data is not None else is_logged_in(text)

    def logged_out(f: Fetched) -> bool:
        data = _thread_json_data(f.html, tid)
        return login_redirect(f) or (data is not None and _json_says_logged_out(data[0].get("data") or {}))

    try:
        f = get_page(url, fresh, logged_in, logged_out)
    except Stopped as e:
        v = {"status": "not run", "why": f"the run stopped ({e.reason})"}
    except Fail as e:
        if e.code not in (EXIT_SCRAPFLY, EXIT_LOGGED_OUT):
            raise
        st = stop_run("logged out" if e.code == EXIT_LOGGED_OUT else "fetch error", str(e))
        v = {"status": "not run", "why": f"fetching Reddit's data failed ({st.reason})"}
    else:
        data = _thread_json_data(f.html, tid) if f.status == 200 else None
        if data is None:
            saved = keep_refused(f, "unexpected page")
            v = {"status": "not run", "why": f"Reddit's data came back as an unexpected page (status {f.status})"
                 + (f"; it is saved at {saved}" if saved else "")}
        else:
            cache_put(url, f)
            served, created = _served_comments(data[1])
            since = cov.get("page_time") or time.time()
            newer = [i for i in served if (created.get(i) or 0) > since - 60]   # posted after the main page was read
            for i in newer:
                served.pop(i)
            have = {c.id for c, _ in result["comments"]}
            open_parents = {s.parent for s in result["left_stubs"] if s.why != "removed"}

            def behind_open_link(cid: str) -> bool:
                p, seen = served.get(cid), set()
                while p is not None and p not in have and p not in seen:   # up to the nearest comment shown
                    seen.add(p)
                    p = served.get(p)
                return p in open_parents          # None: a top-level link

            missing = [i for i in served if i not in have]
            unverified = [i for i in missing if behind_open_link(i)]
            v = {"status": "failed" if len(unverified) < len(missing) else "ok", "served": len(served),
                 "missing": [i for i in missing if i not in set(unverified)], "unverified": unverified,
                 "newer": len(newer)}
    cov.update(verify=v, credits=LEDGER.credits, fetches=LEDGER.fetches, cached=LEDGER.cached, seconds=LEDGER.seconds(),
               allowance=allowance_summary(), stopped=LEDGER.stopped.summary() if LEDGER.stopped else None,
               saved_pages=list(LEDGER.saved))
    return v


# --------------------------------------------------------------------------- search command

def _int(text: str) -> int | None:
    m = re.search(r"-?[\d,]+", text or "")
    return int(m.group(0).replace(",", "")) if m else None


PREVIEW = 500   # characters of a post's body shown in a result list


def _preview(text: str, limit: int = PREVIEW) -> str:
    """`text` cut to about `limit` characters at a word boundary, with "…" when shortened."""
    if len(text) <= limit:
        return text
    cut = text[:limit + 1]
    space = cut.rfind(" ")
    return (cut[:space] if space > limit * 0.6 else text[:limit]).rstrip() + "…"


def _full_body(r: Tag) -> str:
    """A search result's whole post body as markdown (the page carries all of it)."""
    node = r.select_one("div.search-result-body div.md") or r.select_one("div.search-result-body")
    if not node:
        return ""
    try:
        return clean(md(node))
    except Exception:  # noqa: BLE001 - plain text rather than lose the body
        return clean(node.get_text("\n", strip=True))


def parse_search(html: str, full_body: bool = False) -> tuple[list[dict], str | None]:
    """Search results; with full_body each also carries "body", the whole post body."""
    soup = BeautifulSoup(html, "lxml")
    results = []
    for r in soup.select("div.search-result-link"):
        title = r.select_one("a.search-title")
        if not title:
            continue
        href = title.get("href", "")
        m = re.search(r"/r/([\w-]+)/comments/([a-z0-9]+)/([^/?#]*)", href)
        comments_a = r.select_one("a.search-comments")
        if not m and comments_a:
            m = re.search(r"/r/([\w-]+)/comments/([a-z0-9]+)/([^/?#]*)", comments_a.get("href", ""))
        tm = r.select_one("span.search-time time")
        author = r.select_one("span.search-author a.author, a.search-author, span.search-author a")
        sub = r.select_one("a.search-subreddit-link")
        body = r.select_one("div.search-result-body div.md, div.search-result-body")
        link = r.select_one("a.search-link")
        excerpt = re.sub(r"\s+", " ", body.get_text(" ", strip=True)) if body else ""
        results.append({
            "id": m.group(2) if m else (r.get("data-fullname") or "")[3:],
            "title": title.get_text(" ", strip=True),
            "subreddit": m.group(1) if m else (sub.get_text(strip=True).removeprefix("r/") if sub else ""),
            "score": _int(r.select_one("span.search-score").get_text()) if r.select_one("span.search-score") else None,
            "num_comments": _int(comments_a.get_text()) if comments_a else None,
            "created": tm.get("datetime") if tm else None,
            "age": tm.get_text(strip=True) if tm else None,
            "author": author.get_text(strip=True) if author else None,
            "permalink": f"{WWW}/r/{m.group(1)}/comments/{m.group(2)}/{m.group(3)}/" if m else _abs(href),
            "link": _abs(link.get("href", "")) if link else None,
            "excerpt": _preview(excerpt),
        })
        if full_body:
            results[-1]["body"] = _full_body(r)
    return results, _next_after(soup)


def _next_after(soup) -> str | None:
    """The after= token of a listing page's "next" link."""
    nxt = soup.select_one("span.nextprev a[rel~=next], .nav-buttons a[rel~=next]")
    am = re.search(r"[?&]after=([\w]+)", nxt.get("href", "")) if nxt else None
    return am.group(1) if am else None


def _page_failure(f: Fetched, what: str) -> Fail:
    """Why page 1 of a listing is not the listing (after any community check)."""
    if f.status == 404:
        return Fail(f"{what} not found (Reddit status 404)")
    if f.status == 403:
        saved = keep_refused(f, "refused 403")
        return Fail(f"{what}: refused (403) by old Reddit's own logged-in page, with no reason given: "
                    "a private community, or a block; skip it" + (f" (the page is saved at {saved})" if saved else ""))
    saved = keep_refused(f, "unexpected page")
    return Fail(f"{what}: Reddit served an unexpected page (status {f.status})" + (f"; it is saved at {saved}" if saved else ""))


def _read_pages(base: str, params: dict, pages: int, fresh: bool, parse, valid, what: str, first_check=None,
                test=None, logged_out=None) -> tuple[list[dict], int, dict | None]:
    """Read up to `pages` pages of an old Reddit listing, following its after= token: the loop that
    search, browse and communities share. Pages come from the page cache when they can; a page is
    cached only if it has results. Every page must pass `valid(f)`:
    - page 1 that fails: `first_check(f)` may raise a Fail for a refused or missing community,
      else it is a 404, a 403 or an unexpected page (exit 4);
    - a later page that fails: a 403 is a block (the run stops, exit 6); anything else ends the
      listing with a reason, returned as `incomplete`.
    A valid page with no "next" link is the normal end. A limit, logout or failure after page 1
    keeps the pages already read (LEDGER.stopped says why); on page 1 it raises."""
    results: list[dict] = []
    seen: set[str] = set()
    after = None
    pages_read = 0
    incomplete = None
    for page_no in range(pages):
        if after:
            params.update({"after": after, "count": len(results)})
        url = base + "?" + urlencode(params)
        try:
            f = get_page(url, fresh, test, logged_out)
        except Exception as e:     # noqa: BLE001 - a limit, logout or failure after page 1 keeps the pages already read
            if page_no == 0 or (isinstance(e, Fail) and e.code not in (EXIT_PARTIAL, EXIT_SCRAPFLY, EXIT_LOGGED_OUT)):
                raise
            if not isinstance(e, Stopped):
                stop_run("logged out" if isinstance(e, Fail) and e.code == EXIT_LOGGED_OUT else "fetch error",
                         str(e) if isinstance(e, Fail) else f"{type(e).__name__}: {redact(e)[:200]}")
            break
        if not valid(f):
            if page_no == 0:
                if first_check:
                    first_check(f)
                raise _page_failure(f, what)
            if f.status == 403:    # a later page of a listing Reddit has just served: a block
                stop_run("blocked", f"blocked: Reddit status 403 on page {page_no + 1} of a listing it had just served",
                         keep_refused(f, "blocked"))
                break
            why = "not found" if f.status == 404 else "unexpected page"
            incomplete = {"reason": why, "detail": f"{why}: Reddit status {f.status}",
                          "saved_page": keep_refused(f, why) if why == "unexpected page" else None}
            log(f"page {page_no + 1}: {incomplete['detail']}; the pages before it are kept")
            break
        pages_read += 1
        got, after = parse(f.html)
        if got and f.status == 200:  # never cache an empty result page
            cache_put(url, f)
        results += [g for g in got if g["id"] not in seen]
        seen.update(g["id"] for g in got)
        if not got and page_no == 0:
            log(f"no results on the first page (Reddit status {f.status})")
        if not after:
            break
    return results, pages_read, incomplete


def _ledger_fields() -> dict:
    return {"credits": LEDGER.credits, "fetches": LEDGER.fetches, "new_browser_sessions": LEDGER.new_sessions,
            "seconds": LEDGER.seconds(), "cached": LEDGER.cached,
            "stopped": LEDGER.stopped.summary() if LEDGER.stopped else None, "saved_pages": list(LEDGER.saved),
            "allowance": allowance_summary()}


def _community_check(sub: str):
    """A first_check for a community's page 1 that is not its listing: the same messages and exit
    codes as for threads. A 403 or anything else unrecognised is left to _page_failure."""
    def check_page(f: Fetched) -> None:
        kind = community_refusal(f)
        if kind:
            raise Fail(f"r/{sub} is {COMMUNITY[kind]} (Reddit status {f.status}); skip it")
        if f.status == 404:
            raise Fail(f"r/{sub} not found (Reddit status 404): banned, deleted, or a wrong name")
        if urlparse(f.url).path.startswith("/subreddits/search"):
            raise Fail(f"r/{sub} does not exist: Reddit sent the request to its community search")
    return check_page


def _search_page(f: Fetched) -> bool:
    """Old Reddit's search page, with or without results."""
    return f.status == 200 and bool(re.search(r'<body[^>]*class="[^"]*\bsearch-page\b', f.html)
                                    or re.search(r"""class=["'][^"']*\bsearch-result-listing\b""", f.html))


def _drop_few_comments(res: dict, min_comments: int) -> dict:
    """--min-comments: drop results with fewer comments, and say how many went."""
    if min_comments:
        before = len(res["results"])
        res["results"] = [r for r in res["results"] if r["num_comments"] is None or r["num_comments"] >= min_comments]
        res.update(min_comments=min_comments, dropped_min_comments=before - len(res["results"]))
    return res


def search(query: str, sub: str | None, sort: str, period: str, limit: int, pages: int, fresh: bool = False,
           min_comments: int = 0, full_body: bool = False) -> dict:
    base = f"{OLD}/r/{sub}/search" if sub else f"{OLD}/search"
    params = {"q": query, "sort": sort, "t": period, "limit": limit, "type": "link"}
    if sub:
        params["restrict_sr"] = "on"
    cache_prune()
    parse = (lambda html: parse_search(html, True)) if full_body else parse_search
    results, pages_read, incomplete = _read_pages(base, params, pages, fresh, parse, _search_page,
                                                  f"r/{sub}" if sub else "search", _community_check(sub) if sub else None)
    return _drop_few_comments({"query": query, "subreddit": sub, "sort": sort, "time": period, "results": results,
                               "pages_read": pages_read, "incomplete": incomplete, **_ledger_fields()}, min_comments)


# --------------------------------------------------------------------------- browse command

LISTING_SORTS = ("hot", "new", "top", "rising", "controversial")


def parse_listing(html: str) -> tuple[list[dict], str | None]:
    """A community's listing page (/r/<sub>/, /r/<sub>/top/, ...): `#siteTable > div.thing.link`,
    everything in data-* attributes. Listings carry no self-post bodies (the expando loads them
    on click), so `excerpt` stays empty; link posts give their link."""
    soup = BeautifulSoup(html, "lxml")
    results = []
    for t in soup.select("#siteTable > div.thing.link"):
        cls = t.get("class") or []
        if "promoted" in cls or t.get("data-promoted") == "true":
            continue                    # an advert
        title = t.select_one("a.title")
        perm = t.get("data-permalink") or ""
        url = t.get("data-url") or ""
        tm = t.select_one("p.tagline time")
        flair = t.select_one("span.linkflairlabel")
        ts = t.get("data-timestamp") or ""
        results.append({
            "id": (t.get("data-fullname") or "")[3:],
            "title": title.get_text(" ", strip=True) if title else "",
            "subreddit": t.get("data-subreddit") or "",
            "score": int(t["data-score"]) if (t.get("data-score") or "").lstrip("-").isdigit() else None,
            "num_comments": int(t["data-comments-count"]) if (t.get("data-comments-count") or "").isdigit() else None,
            "created": tm.get("datetime") if tm else (
                datetime.fromtimestamp(int(ts) / 1000, timezone.utc).isoformat() if ts.isdigit() else None),
            "age": tm.get_text(strip=True) if tm else None,
            "author": t.get("data-author") or None,
            "permalink": _abs(perm),
            "link": None if (not url or url.startswith("/r/") or "self" in cls) else _abs(url),
            "excerpt": "",
            "flair": (flair.get("title") or flair.get_text(strip=True)) if flair else "",
            "nsfw": t.get("data-nsfw") == "true",
            "pinned": "stickied" in cls,
        })
    return results, _next_after(soup)


def browse(sub: str, sort: str, period: str, limit: int, pages: int, fresh: bool = False, min_comments: int = 0) -> dict:
    sub = re.sub(r"^/?r/", "", sub.strip()).strip("/")
    if not re.fullmatch(r"[A-Za-z0-9_]{2,21}", sub):
        raise Fail(f"not a community name: {sub!r}", EXIT_USAGE)
    base = f"{OLD}/r/{sub}/" + ("" if sort == "hot" else f"{sort}/")
    params: dict = {"limit": limit}
    if sort in ("top", "controversial"):
        params["t"] = period
    cache_prune()

    def listing_page(f: Fetched) -> bool:  # the community's own listing, not a redirect elsewhere
        return (f.status == 200 and 'id="siteTable"' in f.html
                and urlparse(f.url).path.lower().startswith(f"/r/{sub.lower()}"))

    results, pages_read, incomplete = _read_pages(base, params, pages, fresh, parse_listing, listing_page,
                                                  f"r/{sub}", _community_check(sub))
    return _drop_few_comments({"subreddit": sub, "sort": sort, "time": params.get("t"), "results": results,
                               "pages_read": pages_read, "incomplete": incomplete, **_ledger_fields()}, min_comments)


# --------------------------------------------------------------------------- communities command

def _sr_data(text: str) -> dict | None:
    """The `data` of a /subreddits/search.json listing, or None if it is not one."""
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if not (isinstance(data, dict) and data.get("kind") == "Listing"
            and isinstance((data.get("data") or {}).get("children"), list)):
        return None
    return data["data"]


def _sr_listing(text: str) -> list | None:
    data = _sr_data(text)
    return data["children"] if data is not None else None


def _sr_says_logged_out(data: dict) -> bool:
    """The page as a whole says logged out: Reddit's data.modhash is there but empty (logged in it
    is a 50-character token, checked 26 November 2026), and no community has a true/false
    user_is_subscriber (the second sign: null when logged out). A missing modhash, or missing
    or mixed user_is_subscriber fields, never count as a logout."""
    subscribed = any(isinstance((k.get("data") or {}).get("user_is_subscriber"), bool) for k in data["children"])
    return "modhash" in data and not data["modhash"] and not subscribed


def _sr_logged_in(text: str) -> bool:
    """A JSON listing that does not say logged out; or an old Reddit HTML page with the logout form
    (logged in, but not the listing: the page check then calls it an unexpected page)."""
    data = _sr_data(text)
    return (not _sr_says_logged_out(data)) if data is not None else is_logged_in(text)


def _sr_logged_out(f: Fetched) -> bool:
    data = _sr_data(f.html)
    return login_redirect(f) or (data is not None and _sr_says_logged_out(data))


def parse_communities(text: str) -> tuple[list[dict], str | None]:
    """old Reddit's community search as JSON (/subreddits/search.json): its HTML page no longer
    shows subscriber counts, the JSON still does."""
    kids = _sr_listing(text) or []
    results = []
    for k in kids:
        d = k.get("data") or {}
        name = d.get("display_name") or ""
        if not name:
            continue
        desc = re.sub(r"\s+", " ", d.get("public_description") or d.get("title") or "").strip()
        results.append({
            "id": name.lower(),
            "name": name,
            "subscribers": d.get("subscribers") if isinstance(d.get("subscribers"), int) else None,
            "description": desc[:200] + ("…" if len(desc) > 200 else ""),
            "nsfw": bool(d.get("over18")),
            "type": d.get("subreddit_type") or "",
            "link": f"{WWW}/r/{name}/",
        })
    after = (json.loads(text).get("data") or {}).get("after") if kids else None
    return results, after


def communities(query: str, limit: int, pages: int, fresh: bool = False) -> dict:
    cache_prune()
    results, pages_read, incomplete = _read_pages(
        f"{OLD}/subreddits/search.json", {"q": query, "limit": limit}, pages, fresh, parse_communities,
        lambda f: f.status == 200 and _sr_data(f.html) is not None, "community search",
        test=_sr_logged_in, logged_out=_sr_logged_out)
    return {"query": query, "results": results, "pages_read": pages_read, "incomplete": incomplete, **_ledger_fields()}


# --------------------------------------------------------------------------- rendering result lists

def _incomplete_line(res: dict) -> list[str]:
    st, inc = res.get("stopped"), res.get("incomplete")
    if not (st or inc):
        return []
    head = f"> INCOMPLETE: read {res['pages_read']} result pages; page {res['pages_read'] + 1} was not loaded "
    if st:
        return [head + f"({st['detail']})." + _saved_note(res.get("saved_pages"))
                + f" Pages already read are cached. {st['advice']}."]
    return [head + f"({inc['detail']})." + _saved_note([inc["saved_page"]] if inc.get("saved_page") else None)
            + " Rerunning will not load these."]


def _count_line(res: dict, what: str) -> str:
    return (f"{len(res['results'])} {what} · {res['credits']} credits · {res['seconds']}s"
            + (" · plus ~15-20 for a new browser session" if res["new_browser_sessions"] else "")
            + (f" · {res['cached']} pages from the cache (0 credits)" if res.get("cached") else "")
            + (f" · {res['dropped_min_comments']} with fewer than {res['min_comments']} comments left out"
               if res.get("min_comments") else "")
            + _allowance_text(res.get("allowance")).rstrip(".").replace(" Reddit allowance", " · Reddit allowance"))


def _post_lines(r: dict, head: str) -> list[str]:
    bits = [f"r/{r['subreddit']}"]
    if r["score"] is not None:
        bits.append(f"{r['score']} points")
    if r["num_comments"] is not None:
        bits.append(f"{r['num_comments']} comments")
    if r["age"]:
        bits.append(r["age"])
    if r["author"]:
        bits.append(f"u/{r['author']}")
    if r.get("flair"):
        bits.append(f"flair: {r['flair']}")
    if r.get("nsfw"):
        bits.append("NSFW")
    bits.append(f"id {r['id']}")
    out = [f"{head} [{r['title']}]({r['permalink']}) · " + " · ".join(bits)]
    if r["link"] and "reddit.com" not in r["link"] and "redd.it" not in r["link"]:
        out.append(f"   link: {r['link']}")
    if r["excerpt"]:
        out.append(f"   > {r['excerpt']}")
    return out


def render_search(res: dict) -> str:
    where = f" in r/{res['subreddit']}" if res["subreddit"] else ""
    out = _incomplete_line(res)
    out += [f"## Reddit search{where}: \"{res['query']}\" (sort={res['sort']}, t={res['time']})",
            _count_line(res, "results"), ""]
    for i, r in enumerate(res["results"], 1):
        out += _post_lines(r, f"{i}.")
    if not res["results"]:
        out.append("(no results)")
    return "\n".join(out) + "\n"


def render_browse(res: dict) -> str:
    pinned = [r for r in res["results"] if r.get("pinned")]
    ranked = [r for r in res["results"] if not r.get("pinned")]
    out = _incomplete_line(res)
    out += [f"## r/{res['subreddit']}: {res['sort']}" + (f" (t={res['time']})" if res["time"] else ""),
            _count_line(res, "posts")
            + (f" · {len(pinned)} pinned by the moderators, outside the ranking" if pinned else ""), ""]
    for r in pinned:
        out += _post_lines(r, "- [pinned]")
    for i, r in enumerate(ranked, 1):
        out += _post_lines(r, f"{i}.")
    if not res["results"]:
        out.append("(no posts)")
    return "\n".join(out) + "\n"


def render_communities(res: dict) -> str:
    out = _incomplete_line(res)
    out += [f"## Reddit communities: \"{res['query']}\"", _count_line(res, "communities"), ""]
    for i, c in enumerate(res["results"], 1):
        bits = [f"{c['subscribers']:,} subscribers" if c["subscribers"] is not None else "subscribers unknown"]
        if c["nsfw"]:
            bits.append("NSFW")
        if c["type"] and c["type"] != "public":
            bits.append(c["type"])
        out.append(f"{i}. r/{c['name']} · " + " · ".join(bits) + f" · {c['link']}")
        if c["description"]:
            out.append(f"   > {c['description']}")
    if not res["results"]:
        out.append("(no communities)")
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- check command

def _me_name(text: str) -> str | None:
    """The username in /api/me.json (logged out it has no data.name). Nothing else is read."""
    try:
        data = json.loads(text)
    except ValueError:
        return None
    return ((data.get("data") or {}).get("name")) if isinstance(data, dict) else None


def _me_logged_out(f: Fetched) -> bool:
    """Logged out, /api/me.json answers with JSON that has no name, or redirects to login.
    Anything else (a block page, "whoa there") is not taken as a logout."""
    if login_redirect(f):
        return True
    try:
        data = json.loads(f.html)
    except ValueError:
        return False
    return isinstance(data, dict) and not _me_name(f.html)


def check(fresh: bool) -> dict:
    """Ask Reddit who this session is: /api/me.json, 1 credit, a few KB."""
    if fresh:
        clear_state()
    f = fetch_logged_in(f"{OLD}/api/me.json", test=lambda text: bool(_me_name(text)), logged_out=_me_logged_out)
    name = _me_name(f.html)
    st = load_state() or {}
    return {"logged_in": bool(name), "user": name, "session": st.get("id"),
            "session_created": datetime.fromtimestamp(st["created"], timezone.utc).isoformat() if st.get("created") else None,
            "credits_spent": LEDGER.credits, "new_browser_sessions": LEDGER.new_sessions, "account": account_credits(),
            "allowance": allowance_summary()}


# --------------------------------------------------------------------------- login command

# Finds Reddit's own login inputs through shadow roots; returns value LENGTHS only.
FIND_JS = """() => {
  const all = (root, sel, acc = []) => { root.querySelectorAll(sel).forEach(e => acc.push(e));
    root.querySelectorAll('*').forEach(n => n.shadowRoot && all(n.shadowRoot, sel, acc)); return acc; };
  const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const p = all(document, 'input[type=password]').filter(e => e.id !== '__ab_pw').find(vis);
  const u = all(document, 'input[name=username]').filter(e => e.id !== '__ab_user').find(vis);
  return {pw: p ? p.value.length : -1, user: u ? u.value.length : -1}; }"""

RECTS_JS = """() => {
  const all = (root, sel, acc = []) => { root.querySelectorAll(sel).forEach(e => acc.push(e));
    root.querySelectorAll('*').forEach(n => n.shadowRoot && all(n.shadowRoot, sel, acc)); return acc; };
  const box = sel => { const e = all(document, sel).find(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; });
    if (!e) return null; const r = e.getBoundingClientRect(); return {x: r.x + r.width / 2, y: r.y + r.height / 2}; };
  return {user: box('input[name=username]'), pw: box('input[type=password]')}; }"""

# A plain light-DOM login form the browser's password manager does recognise (Reddit's own
# form sits in shadow DOM, which Chromium's autofill ignores).
STANDIN_JS = """() => {
  if (document.getElementById('__ab_clone')) return true;
  const f = document.createElement('form'); f.id = '__ab_clone'; f.action = '/login'; f.method = 'post';
  f.style.cssText = 'position:fixed;top:12px;left:12px;z-index:2147483647;background:#fff;padding:8px';
  f.innerHTML = '<input type="text" name="username" id="__ab_user" autocomplete="username">'
    + '<input type="password" name="password" id="__ab_pw" autocomplete="current-password">'
    + '<button type="submit">Log in</button>';
  f.addEventListener('submit', e => e.preventDefault());
  (document.body || document.documentElement).appendChild(f); return true; }"""

CODE_WORDS = ("verification code", "check your email", "check your inbox", "enter the code", "6-digit")


def _read_password_from_vault(country: str) -> tuple[str, str]:
    """A short plain session with the vault autofills a stand-in form; read the value back.
    This works only because Scrapfly's vault does not redact filled values (REFERENCE.md)."""
    from playwright.sync_api import sync_playwright

    v = vault()
    sid = f"rdtv{int(time.time())}"
    ws = _ws_url(vault=v["name"], vault_key=v["key"], proxy_pool="public_residential_pool", country=country,
                 lang="en", languages="en-US,en", session=sid, auto_close=True, timeout=300, target_url=WWW,
                 block_media=True, block_fonts=True, block_images=True)
    username, value = "", ""
    try:
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(ws, timeout=90000)
            try:
                ctx = browser.contexts[0]
                page = ctx.pages[0] if ctx.pages else ctx.new_page()
                cdp = ctx.new_cdp_session(page)
                cdp.send("PasswordManager.enable", {"nativeUi": False})
                page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=120000)
                page.wait_for_timeout(2000)
                for _ in range(40):
                    creds = cdp.send("PasswordManager.listCredentials", {"originFilter": WWW}).get("credentials") or []
                    if creds:
                        username = creds[0].get("username") or ""
                        break
                    time.sleep(0.25)
                page.evaluate(STANDIN_JS)
                page.click("#__ab_user")
                for _ in range(40):
                    value = page.evaluate("() => document.getElementById('__ab_pw').value")
                    if value:
                        break
                    page.wait_for_timeout(250)
                _remember(value)
                page.evaluate("() => document.getElementById('__ab_clone').remove()")
            finally:
                browser.close()
    finally:
        _stop_browser_session(sid)
    log(f"vault read: username {'found' if username else 'missing'}, password {'found' if value else 'missing'}")
    if not (username and value):
        raise Fail("the vault did not fill the Reddit credential (is the password item still in the vault?)",
                   EXIT_LOGIN_FAILED)
    return username, value


def _unblock_login(username: str, secret: str, country: str) -> list[dict]:
    """Type the credential with real key events into an Unblock session's login form, click
    the visible "Log In" button, and return Reddit's cookies (values stay in memory)."""
    from playwright.sync_api import sync_playwright

    t = time.time()
    r = requests.post(f"{BROWSER_HOST}/unblock", params={"key": api_key()}, timeout=320,
                      json={"url": LOGIN_URL, "country": country, "timeout": 120, "browser_timeout": 600})
    try:
        body = r.json()
    except ValueError:
        body = {}
    if r.status_code >= 300 or not body.get("ws_url"):
        raise Fail(f"Scrapfly /unblock failed: HTTP {r.status_code} {redact(str(body.get('message') or ''))[:200]}",
                   EXIT_LOGIN_FAILED)
    sid = body.get("session_id")
    log(f"unblock session ready in {round(time.time() - t, 1)}s")
    cookies: list[dict] = []
    outcome = "not-logged-in"
    try:
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(body["ws_url"], timeout=90000)
            try:
                ctx = browser.contexts[0]
                page = ctx.pages[0] if ctx.pages else ctx.new_page()
                page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=120000)
                page.wait_for_timeout(5000)
                rects = page.evaluate(RECTS_JS)
                if not (rects.get("user") and rects.get("pw")):
                    raise Fail("the Unblock session did not show Reddit's login form", EXIT_LOGIN_FAILED)
                for key, text in (("user", username), ("pw", secret)):
                    try:
                        page.mouse.click(rects[key]["x"], rects[key]["y"])
                        page.wait_for_timeout(400)
                        for ch in text:
                            page.keyboard.type(ch)
                            page.wait_for_timeout(random.randint(60, 170))
                    except Exception as e:  # noqa: BLE001 - never surface the message: it could echo the text
                        raise Fail(f"typing into the {key} field failed ({type(e).__name__})", EXIT_LOGIN_FAILED) from None
                lens = page.evaluate(FIND_JS)
                ok_typed = lens.get("user") == len(username) and lens.get("pw") == len(secret)
                log(f"typed into Reddit's form: lengths {'match' if ok_typed else 'DO NOT match'}")
                buttons = page.locator("button", has_text="Log In")
                visible = [i for i in range(buttons.count()) if buttons.nth(i).is_visible()]
                if not visible:
                    raise Fail("no visible Log In button", EXIT_LOGIN_FAILED)
                buttons.nth(visible[-1]).click()
                for _ in range(15):
                    page.wait_for_timeout(5000)
                    names = {c["name"] for c in ctx.cookies() if c["domain"].endswith("reddit.com")}
                    if "reddit_session" in names:
                        outcome = "logged-in"
                        break
                    text = page.evaluate("() => document.body.innerText.slice(0, 2000)").lower()
                    if any(w in text for w in CODE_WORDS):
                        outcome = "needs-email-code"
                        break
                if outcome == "logged-in":
                    page.goto(WWW + "/", wait_until="domcontentloaded", timeout=120000)
                    page.wait_for_timeout(4000)
                    log(f"home page user menu after login: {'shown' if page.evaluate(USER_MENU_JS) else 'not shown'}")
                    cookies = [c for c in ctx.cookies() if c["domain"].endswith("reddit.com")]
                    for c in cookies:
                        _remember(c.get("value"))
            finally:
                browser.close()
    finally:
        if sid:
            _stop_browser_session(sid)
    if outcome == "needs-email-code":
        raise Fail("Reddit asked for an emailed verification code: Kasey must log in once by hand", EXIT_LOGIN_FAILED)
    if outcome != "logged-in":
        raise Fail("clicked Log In but no reddit_session cookie appeared within 75s", EXIT_LOGIN_FAILED)
    return cookies


def _vault_items() -> list[dict]:
    v = vault()
    r = requests.get(f"{BROWSER_HOST}/vault/{v['id']}/item", params={"key": api_key()}, timeout=30)
    if r.status_code >= 300:
        raise Fail(f"could not list vault items: HTTP {r.status_code}", EXIT_LOGIN_FAILED)
    return [{k: i.get(k) for k in ("id", "type", "label")} for i in (r.json().get("items") or [])]


def _replace_vault_cookies(cookies: list[dict]) -> int:
    """Seal fresh cookies into the vault, then delete the old reddit-cookie-* items. Old items
    stay if the essential reddit_session cookie could not be saved."""
    v = vault()
    hdr = {"X-Vault-Key": v["key"]}
    old = [i for i in _vault_items() if i["type"] == "cookie" and (i["label"] or "").startswith(COOKIE_PREFIX)]

    def post(label: str, secret: dict) -> requests.Response:
        return requests.post(f"{BROWSER_HOST}/vault/{v['id']}/item", params={"key": api_key()}, headers=hdr,
                             timeout=30, json={"type": "cookie", "label": label, "origin": WWW, "secret": secret})

    def delete(item_id: str) -> int:
        return requests.delete(f"{BROWSER_HOST}/vault/{v['id']}/item/{item_id}", params={"key": api_key()},
                               timeout=30).status_code

    saved: list[str] = []
    failed: list[str] = []
    for c in cookies:
        secret = {k: c[k] for k in ("name", "value", "domain", "path", "secure", "httpOnly") if k in c}
        if c.get("sameSite"):
            secret["sameSite"] = c["sameSite"]
        if (c.get("expires") or -1) > 0:
            secret["expires"] = int(c["expires"])  # the vault rejects a fractional expires
        label = f"{COOKIE_PREFIX}{c['name']}-{c['domain'].lstrip('.')}"[:64]
        r = post(label, secret)
        if r.status_code >= 300:
            for dup in [i for i in old if i["label"] == label]:
                delete(dup["id"])
                old.remove(dup)
            r = post(label, secret)
        (saved if r.status_code < 300 else failed).append(c["name"])
        if r.status_code >= 300:
            log(f"vault refused cookie {c['name']}: HTTP {r.status_code} {redact(r.text)[:160]}")
    if "reddit_session" not in saved:
        raise Fail("could not save the new reddit_session cookie to the vault; old items left in place",
                   EXIT_LOGIN_FAILED)
    removed = sum(delete(i["id"]) < 300 for i in old)
    log(f"vault: saved {len(saved)} fresh cookie items, removed {removed} old ones"
        + (f", failed: {', '.join(sorted(failed))}" if failed else ""))
    return len(saved)


def login(force: bool, country: str) -> dict:
    if not force:
        try:
            st = check(fresh=False)
            if st["logged_in"]:
                return {"outcome": "already-logged-in", **st}
        except Fail as e:
            if e.code != EXIT_LOGGED_OUT:
                raise
    log("logging in: reading the credential from the vault (residential session, ~1 min)")
    username, secret = _read_password_from_vault(country)
    try:
        cookies = _unblock_login(username, secret, country)
    finally:
        secret = ""
    _replace_vault_cookies(cookies)
    clear_state()
    try:
        st = check(fresh=False)  # a new cookie session from the fresh vault items
    except Fail as e:
        raise Fail(f"logged in and saved the cookies, but a session made from them failed: {e}", EXIT_LOGIN_FAILED) from None
    return {"outcome": "logged-in" if st["logged_in"] else "login-saved-but-check-failed", **st}


# --------------------------------------------------------------------------- CLI

def emit(text: str, out: str | None, summary: str = "") -> None:
    if out:
        Path(out).write_text(text, encoding="utf-8")
        print((summary + "\n" if summary else "") + f"written to {out} ({len(text):,} chars, ~{len(text) // 4:,} tokens)")
    else:
        sys.stdout.write(text)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="reddit.py", description=__doc__.split("\n\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True, metavar="{thread,search,browse,communities,check,login}")
    t = sp.add_parser("thread", help="read a whole thread as compact markdown")
    t.add_argument("thread", help="thread id (e.g. 1stz6gd) or any reddit thread URL")
    t.add_argument("--sort", choices=list(SORTS), default="best")
    t.add_argument("--scores", action="store_true", help="show each comment's points")
    t.add_argument("--max-fetches", type=int, default=30,
                   help="extra pages for hidden replies, 1 credit each unless cached (default 30)")
    t.add_argument("--fresh", action="store_true", help="ignore the page cache and fetch every page again")
    t.add_argument("--ids", action="store_true", help="show each comment's id after its author, for linking to it")
    t.add_argument("--verify", action="store_true",
                   help="compare the output with Reddit's own JSON for the thread (1 extra credit); exit 7 if it disagrees")
    t.add_argument("--min-score", type=int, metavar="N",
                   help="print only comments with N+ points, their parents and the poster's (implies --scores)")
    t.add_argument("--wait", action="store_true",
                   help="when Reddit's allowance runs out or it answers 429, sleep until it resets and carry on "
                        "(at most 2 waits, none over 11 minutes)")
    t.add_argument("--json", action="store_true")
    t.add_argument("-o", "--out", help="write to this file and print only the coverage summary")
    s = sp.add_parser("search", help="search Reddit posts")
    s.add_argument("query")
    s.add_argument("--sub", help="search inside one subreddit")
    s.add_argument("--sort", choices=["relevance", "top", "new", "comments"], default="relevance")
    s.add_argument("--time", choices=["hour", "day", "week", "month", "year", "all"], default="all")
    s.add_argument("--limit", type=int, default=25, help="results per page, up to 100 (default 25)")
    s.add_argument("--pages", type=int, default=1, help="pages to fetch, 1 credit each unless cached (default 1)")
    s.add_argument("--fresh", action="store_true", help="ignore the page cache and fetch every page again")
    s.add_argument("--min-comments", type=int, default=0, metavar="N", help="drop results with fewer than N comments")
    s.add_argument("--wait", action="store_true",
                   help="when Reddit's allowance runs out or it answers 429, sleep until it resets and carry on "
                        "(at most 2 waits, none over 11 minutes)")
    s.add_argument("--json", action="store_true")
    s.add_argument("-o", "--out")
    b = sp.add_parser("browse", help="a community's posts, hot, new, top, rising or controversial")
    b.add_argument("community", help="community name, e.g. LocalLLaMA or r/LocalLLaMA")
    b.add_argument("--sort", choices=list(LISTING_SORTS), default="hot")
    b.add_argument("--time", choices=["hour", "day", "week", "month", "year", "all"], default="all",
                   help="period for --sort top or controversial (default all)")
    b.add_argument("--limit", type=int, default=25, help="posts per page, up to 100 (default 25)")
    b.add_argument("--pages", type=int, default=1, help="pages to fetch, 1 credit each unless cached (default 1)")
    b.add_argument("--fresh", action="store_true", help="ignore the page cache and fetch every page again")
    b.add_argument("--min-comments", type=int, default=0, metavar="N", help="drop posts with fewer than N comments")
    b.add_argument("--wait", action="store_true",
                   help="when Reddit's allowance runs out or it answers 429, sleep until it resets and carry on "
                        "(at most 2 waits, none over 11 minutes)")
    b.add_argument("--json", action="store_true")
    b.add_argument("-o", "--out")
    cm = sp.add_parser("communities", help="find communities for a topic")
    cm.add_argument("query")
    cm.add_argument("--limit", type=int, default=25, help="communities per page, up to 100 (default 25)")
    cm.add_argument("--pages", type=int, default=1, help="pages to fetch, 1 credit each unless cached (default 1)")
    cm.add_argument("--fresh", action="store_true", help="ignore the page cache and fetch every page again")
    cm.add_argument("--wait", action="store_true",
                   help="when Reddit's allowance runs out or it answers 429, sleep until it resets and carry on "
                        "(at most 2 waits, none over 11 minutes)")
    cm.add_argument("--json", action="store_true")
    cm.add_argument("-o", "--out")
    c = sp.add_parser("check", help="is the cookie session logged in?")
    c.add_argument("--fresh", action="store_true", help="discard the saved scrape session and make a new one")
    lg = sp.add_parser("login", help="log in with the vault password; only when check says logged out")
    lg.add_argument("--force", action="store_true", help="log in even if the session looks logged in")
    lg.add_argument("--country", default="us")
    sp.add_parser("convert").add_argument("html_file")  # offline debugging, deliberately unlisted
    a = ap.parse_args(argv)
    LEDGER.may_wait = bool(getattr(a, "wait", False))

    if a.cmd == "thread":
        res = read_thread(a.thread, a.sort, max(0, a.max_fetches), a.fresh)
        if a.verify:
            verify_thread(res, a.fresh)
        cov = res["coverage"]
        text = thread_json(res, a.min_score) if a.json else render_thread(res, a.scores, a.ids, a.min_score)
        emit(text, a.out, "\n".join(coverage_lines(cov)) if a.json else text.split("\n\n", 1)[0])
        if cov["stopped"]:
            log(f"partial output: {cov['stopped']['advice']}")
            return cov["stopped"]["exit"]
        if cov["verify"] and cov["verify"]["status"] == "failed":
            log(f"--verify: {len(cov['verify']['missing'])} comments in Reddit's own data are missing from the output")
            return EXIT_VERIFY
        if cov["not_loaded"]:
            LEDGER.final_note = "the output is INCOMPLETE: rerunning will not load what is missing"
    elif a.cmd in ("search", "browse", "communities"):
        limit, pages = max(1, min(a.limit, 100)), max(1, a.pages)
        if a.cmd == "search":
            res = search(a.query, a.sub, a.sort, a.time, limit, pages, a.fresh, max(0, a.min_comments))
        elif a.cmd == "browse":
            res = browse(a.community, a.sort, a.time, limit, pages, a.fresh, max(0, a.min_comments))
        else:
            res = communities(a.query, limit, pages, a.fresh)
        render = {"search": render_search, "browse": render_browse, "communities": render_communities}[a.cmd]
        emit(json.dumps(res, ensure_ascii=False, indent=1) if a.json else render(res), a.out)
        if res["stopped"]:
            log(f"partial output: {res['stopped']['advice']}")
            return res["stopped"]["exit"]
        if res.get("incomplete"):
            LEDGER.final_note = "the output is INCOMPLETE: rerunning will not load what is missing"
    elif a.cmd == "check":
        st = check(a.fresh)
        acct = st["account"]
        print(f"{'logged in as u/' + st['user'] if st['logged_in'] else 'LOGGED OUT'} · scrape session {st['session']} "
              f"(created {st['session_created']}) · {st['credits_spent']} scrape credit(s)"
              + (" + ~15-20 for a new browser session" if st["new_browser_sessions"] else "")
              + (f" · account: {acct['remaining']:,} credits left" if acct.get("remaining") is not None else "")
              + _allowance_text(st.get("allowance")).rstrip(".").replace(" Reddit allowance", " · Reddit allowance"))
        return 0 if st["logged_in"] else EXIT_LOGGED_OUT
    elif a.cmd == "login":
        st = login(a.force, a.country)
        print(f"{st['outcome']} · user u/{st.get('user')} · scrape session {st.get('session')}")
        return 0 if st["logged_in"] else EXIT_LOGIN_FAILED
    elif a.cmd == "convert":  # offline: convert a saved old.reddit.com page, no network
        page = parse_page(Path(a.html_file).read_text(encoding="utf-8"))
        tree = Tree()
        tree.merge(page, ROOT)
        rows = list(tree.walk())
        cov = {"reddit_count": page.post["num_comments"] if page.post else None, "in_output": len(rows),
               "removed": sum(c.state == "removed" for c, _ in rows), "deleted": sum(c.state == "deleted" for c, _ in rows),
               "load_more_found": sum(s.kind == "more" for s in page.stubs), "continue_found": sum(s.kind == "continue" for s in page.stubs),
               "load_more_left": sum(s.kind == "more" for s in page.stubs), "continue_left": sum(s.kind == "continue" for s in page.stubs),
               "replies_behind_left_stubs": sum(s.count or 0 for s in page.stubs) or None, "fetches": 0, "credits": 0,
               "new_browser_sessions": 0, "seconds": 0, "sort": "best"}
        sys.stdout.write(render_thread({"post": page.post, "comments": rows, "left_stubs": page.stubs, "coverage": cov}))
    return 0


def exit_meaning(code: int) -> str:
    """What an exit code means, for the last stderr line."""
    if code == 0:
        return "done" + (f", but {LEDGER.final_note}" if LEDGER.final_note else "")
    if code == EXIT_PARTIAL:
        after = LEDGER.stopped.after if LEDGER.stopped else clock(time.time() + RERUN_AFTER * 60)
        return (f"stopped early (Reddit is limiting requests, or a fetch failed); anything read is written. "
                f"Run the same command again after {after}")
    return {1: "an unexpected error in the script: tell Kasey",
            2: "bad arguments, or a missing API key or vault file",
            3: "logged out: run `reddit.py login`, then the same command again",
            4: "Scrapfly or Reddit error: read the message above",
            5: "login failed: tell Kasey",
            7: "the output disagrees with Reddit's own data: tell Kasey",
            130: "interrupted"}.get(code, "see the messages above")


def run(argv: list[str] | None = None) -> int:
    """main() with every failure turned into its exit code, and a last stderr line saying what the
    code means, so it survives pipes and shells that lose $?."""
    try:
        code = main(argv)
    except Fail as e:
        log(f"error: {e}")
        code = e.code
    except SystemExit as e:  # argparse: --help (0) or bad arguments (2)
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else EXIT_USAGE)
    except KeyboardInterrupt:
        log("interrupted")
        code = 130
    except Exception as e:  # noqa: BLE001 - last line of defence: redacted, no traceback
        log(f"error: {type(e).__name__}: {redact(e)[:500]}")
        code = 1
    log(f"exit {code}: {exit_meaning(code)}")
    return code


if __name__ == "__main__":
    sys.exit(run())
