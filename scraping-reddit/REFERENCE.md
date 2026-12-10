# scraping-reddit: reference

Background for `scripts/reddit.py`. The measurements behind it are in
`/home/kasey/dev_wsl/projects/agent_browser/docs/findings-2026-11-26-scrapfly-reddit.md`, and the lab
scripts it was ported from are in that project's `lab/` folder.

## Contents

- Skill files
- The route
- Files and keys
- Blocks, rate limits and logouts
- Reddit's allowance and --wait
- The page cache
- How a thread is read
- --verify, --ids and --min-score
- What each address costs
- Exit codes
- How search works
- How browse works
- How communities works
- How login works
- Measured results
- Sessions
- When the script breaks
- Scrapfly limits
- Traps
- Troubleshooting

## Skill files

| File | What it is |
|---|---|
| `SKILL.md` | The commands, costs, modes and failure table |
| `REFERENCE.md` | This file: how it works, measurements, traps |
| `REDDIT-RESEARCHER.md` | The Reddit researcher mode's procedure, limits and report, followed by whichever agent runs that mode |
| `DEEP-RESEARCH.md` | The procedure for Deep Research on Reddit: stages, agents, folders, figures, resuming, the answer |
| `scripts/reddit.py` | Everything Reddit: `thread`, `search`, `browse`, `communities`, `check`, `login` |
| `scripts/deep_research.py` | Deep Research's mechanical steps on a research folder (`--dir`); imports `reddit.py` from its own folder |
| `templates/triage-instructions.md` | The triage agents' instructions; `deep_research.py instructions` fills in the topics, tools, claims and check command from the folder's `research.json`, and the agent fills in the `[[FILL: …]]` parts |
| `templates/reading-instructions.md` | The same for the reading agents |
| `templates/drafting-instructions.md` | The same for the drafting agents, one per lane; their drafts' format is what `draft-check` checks |

Two parts of `reddit.py` exist for `deep_research.py`: `search(..., full_body=True)` gives each result's
whole post body (the search page carries it; the normal output keeps a ~500-character preview), and
`ALLOWANCE_RESERVE` (default 0) keeps that many of Reddit's 100 requests per 10 minutes for other
sessions: `deep_research.py --cap 90` sets it to 10. It is read at call time, like `MIN_GAP` and
`JITTER`.

The first Deep Research run (OpenClaw vs Hermes Agent, 26-27 November 2026) used its own scripts. They
were ported into `deep_research.py`, which rebuilds that run's `posts.jsonl`, triage batches, read
bundles and `coverage.csv` byte for byte from the same inputs. Dropped, because `reddit.py` now
does it: their own search loop (now `search(full_body=True)`, with its page checks, cache and
partial-page handling), stopping on the text "429" (now the `Stopped` exception), and a per-block
request count on the local clock (now a reserve on Reddit's own account-wide counter). Kept: the
6-8 s spacing between page loads (`--gap`, `--jitter`) and the 90-request cap (`--cap`). Changed:
a calibration post labelled by several pilot agents now takes the majority label, not the first
pilot's (2 posts moved from priority 2 to 1 on that run).

## The route

1. **Logged-in browser session from cookies.** A plain Cloud Browser session loads the vault
   `agentbrowser`. Its `reddit-cookie-*` cookie items log the browser in, on the datacenter pool
   (`country=us`, `lang=en`, `auto_close=true`, images, fonts and media blocked). The script opens
   www.reddit.com and confirms the login by the `reddit_session` cookie (names only) or
   `#expand-user-drawer-button`. Then it disconnects; with `auto_close=true` that is a graceful
   stop, and Scrapfly saves the session's profile.
2. **Handoff to the stateless scraper.** The Web Scraping API with `session=cb:<id>` inherits that
   profile: cookies, fingerprint and proxy pool. The id is kept in the state file and reused until
   Reddit redirects a request to its login page or Scrapfly answers
   `ERR::SESSION::CLOUD_BROWSER_NOT_FOUND`. Either one triggers one fresh session and a retry, at
   most once per run. If the fresh session is logged out too, the command exits 3 and `login` is
   needed. A block is not a logout: see below.
3. **old.reddit.com as raw HTML** (`format=raw`), 1 credit per page whatever its size (1.5 MB for
   a 576-comment thread). Never `format=markdown` or `text`: Scrapfly's converters drop everything
   inside `<form>`, which on old Reddit is every comment body.

Logged out, old.reddit.com redirects to a login page, and new Reddit shows about 8 comments of a
thread. Claude in Chrome refuses reddit.com outright.

## Files and keys

| What | Where |
|---|---|
| Scrapfly API key | env `SCRAPFLY_API_KEY`, else `~/.claude-freelance/.claude.json` → `mcpServers.scrapfly-scrape.env.SCRAPFLY_API_KEY` |
| Vault record `{id, name, key}` | `~/.config/agent-browser/vault.json` (mode 600) |
| Saved scrape session `{id, created, last_ok}` | `~/.config/agent-browser/reddit-scrape-session.json` (mode 600); delete it, or run `check --fresh`, to force a new one |
| Request pacing lock (holds the last fetch time) | `~/.config/agent-browser/reddit-fetch.lock` |
| Session-creation lock | `~/.config/agent-browser/reddit-session.lock` |
| Page cache (one JSON file per URL, 6 hours) | `~/.cache/scraping-reddit/` (folder 700, files 600) |
| Pages the script stopped on or did not recognise (newest 10 kept) | `~/.cache/scraping-reddit/refused/<UTC time>-<reason>-<id>.html` (folder 700, files 600) |
| Vault items | password item `reddit-main`; cookie items `reddit-cookie-<name>-<domain>` |

Keys are read inside the script and registered with a redactor. Every log line and error message
passes through it, in raw and URL-encoded forms, so even a WebSocket URL quoted in a Playwright
error comes out as `<redacted>`. During `login`, the password and each cookie value join it too.
No key, password or cookie is written to disk. Cached pages have old Reddit's tokens blanked: the
modhash (per-session form token, also each form's `uh` field) and the `vote_hash` (a 172-character
per-account token). They still hold the account's username and account id, as every logged-in
page does, and site-wide constants from the page's config.

## Blocks, rate limits and logouts

`fetch_logged_in` sorts every answer from Reddit:

| Answer | Treated as | What happens |
|---|---|---|
| Old Reddit's `logout` form on the page (for `check`: `/api/me.json` with a name) | logged in | used |
| A redirect to `/login` (Reddit adds `reason=lor2`), or for `check` `/api/me.json` without a name | logged out | one new session per run at most, then exit 3 |
| 404 | not found | the caller reports it |
| Old Reddit's own private, banned or quarantined page (`img.interstitial-image` named `interstitial-image-private`, `-banned`, `-quarantine`; the image markup only, since the same wording turns up in post titles and bodies), or its over-18 gate (a redirect to `/over18`, never clicked through) | refused | the caller reports it, exit 4 |
| 429, "whoa there, pardner", "blocked by network security", or any other page that is neither logged in nor a login redirect | rate limited or blocked | stop |

A missing logout form alone never counts as a logout. Until 26 November 2026 it did, so a block
page would have made a new browser session (15-20 credits) on every page, and routed around the
block.

**Stop** means the run sends Reddit nothing more: no retry, no new session. The script writes what
it has (the partial thread tree, or the search pages read so far) with an `INCOMPLETE` header that
ends "Reddit is limiting requests; run the same command again after HH:MM" (Reddit's own reset
time when its counters gave one, else 5 minutes on), and exits 6. A block or limit on a thread's
first page writes nothing and exits 6 with the same advice.

A 403 is read by where it comes from:
- **"refused (403) by a page that is not old Reddit's own: blocked, or a private community"**
  (exit 6): the 403 page has neither old Reddit's header nor a private-community marker, so it is
  treated as a block. If a rerun gets the same, the community may be private.
- **"refused (403) by old Reddit's own logged-in page, with no reason given"** (exit 4): Reddit
  itself, logged in, refused the thread without its usual private/banned/quarantined page. Skip it.
- **Any 403 on a hidden-reply page** stops the run as `blocked` (exit 6): Reddit has just served
  that thread, so a private community cannot be the reason.

Trouble on Scrapfly's side (network errors, its throttling or concurrency limit, 5xx) is still
retried 3 times, 4 seconds apart. A page that still cannot be fetched after the first page (that,
or a Reddit 5xx, which is not retried) stops the run with the reason `fetch error`, an HH:MM rerun
time and exit 6; so does a crash while opening a replacement browser session (on the first page
that is exit 4, as nothing was read). A logout part-way (a login redirect even after the one new
session) stops it with the reason `logged out`: the output so far is written and the command exits
3, so run `login`, then the same command, which resumes from the cache. There is no shared pause
between processes or agents; each run finds the limit for itself.

## Reddit's allowance and --wait

Measured on 26 November 2026: Reddit allows the account **100 requests per 10 minutes**, in fixed
blocks aligned to the clock, whoever sends them. Every answer carries the counters, which Scrapfly
passes on in `result.response_headers`: `x-ratelimit-remaining` (98.0), `x-ratelimit-used` (2) and
`x-ratelimit-reset` (seconds to the next block, 536). A 429 says remaining 0.0, used 100.

- The script keeps the last counters of its own run (`LEDGER.allowance`) and shows them on every
  cost line and in `check`: "Reddit allowance: 63 of 100 requests left, resets 17:10".
- **Stop before a refusal**: when the last answer left fewer than 1 request, the next one is not
  sent. The run stops as for a 429 (partial output, exit 6), and the rerun time is now plus `reset`
  plus 5 seconds, rounded up to the minute.
- A 429 takes its time from its own `reset` header; 5 minutes only when the header is missing.
- **`--wait`** (thread, search, browse, communities): instead of stopping, sleep until the reset
  and carry on in the same process, sending the refused request again after a 429. Progress goes to
  stderr. At most 2 waits a run, none over 11 minutes (a longer reset stops as usual). It never
  waits on a block page ("blocked by network security"), or on a "whoa there" page that came with
  status 200; those stop.
- Nothing is shared between processes: each answer reports the count for the whole account, so a
  run that starts while another agent has used the allowance learns it from its first answer. It
  cannot know before that first request.

Every page the script stops on or does not recognise (a block page, a rate-limit page with
content, an `unexpected page`, and "refused (403)" in either form) is saved to
`~/.cache/scraping-reddit/refused/<UTC time>-<reason>-<id>.html`, with the tokens blanked as in
the cache, so a fix can start from evidence. Only the newest 10 are kept, and no age limit
applies. A login page (a final URL containing `/login`, or a password field) is never saved. The
path is printed on stderr and in the `INCOMPLETE` line or the error message, and is in
`coverage.saved_pages` in `--json`.

## The page cache

Every page that passed its validity check (logged in, and the real thing: the thread with its post,
the permalink page of the comment asked for, a search, listing or community page with results) is saved in `~/.cache/scraping-reddit/`, keyed by
a hash of its URL, and used again for 6 hours. Rerunning a command after exit 6 therefore fetches
only the pages still missing, and the coverage header counts cached pages separately ("plus N pages
from the cache (0 credits)"). `--max-fetches` counts cached pages too, so a resumed run covers the
same pages as an uninterrupted one. Expired files are deleted at the start of each `thread` or
`search`. `--fresh` ignores the cache (and refreshes it); use it to see changes within 6 hours,
or when testing the live route. `check` is never cached.

## How a thread is read

1. Fetch `https://old.reddit.com/r/<sub>/comments/<id>/<slug>/?limit=500` when the argument is a link
   with the slug, else `https://old.reddit.com/comments/<id>/?limit=500` (plus `&sort=` when not
   "best"; see "What each address costs"), and parse
   the post (`#siteTable > div.thing.link`, its `data-*` attributes, the `div.expando` body,
   gallery links) and the comment tree (`div.commentarea div.sitetable.nestedlisting`, nested
   `div.thing.comment > div.child > div.sitetable`). Comment ids come from `data-fullname`; deleted
   comments lack it, so the id falls back to the `report-t1_<id>` class.
2. Old Reddit hides replies two ways:
   - **"continue this thread"** (`div.thing.morerecursion`, `span.deepthread a`): replies deeper
     than depth 9. The fix is the parent comment's permalink page.
   - **"load more comments"** (`div.thing.morechildren`): the hidden ids are in the link's
     `onclick`, `morechildren(this, 't3_<post>', '<sort>', '<children>', ...)`. `c1:t1_a,t1_b`
     lists the hidden comments; `d1:t1_<parent>` names only the parent. The stub's own
     `data-fullname` is the parent's or the first child's id, never the full list.
3. Hidden replies are fetched by permalink,
   `https://old.reddit.com/r/<sub>/comments/<id>/<slug>/<comment_id>/?limit=500`, with the thread's real
   slug from the post's permalink (the `_` slug works, but Reddit redirects it, costing 2),
   largest stubs first, up to `--max-fetches`:
   - A "load more" on the thread page is resolved through its **top-level comment's** page. That
     page has the same depth window as the thread page and its own 500-comment budget, so one
     fetch settles every stub in that subtree: the 576-comment test thread needed 21 fetches for
     36 stubs.
   - A stub still shown on the page fetched for it falls back to its own parent's page, then is
     reported as left.
   - A "continue this thread" stub, and any stub found on a permalink page, uses its parent's page.
   - A top-level "load more" (parent is the post) gets one permalink per listed id.
   - A permalink page counts only if it is the genuine page of the comment asked for: logged in,
     the thread's post, the comment area, and a comment tree with that comment as its only root
     (the thread's main page, which also contains top-level comments, has many roots). Otherwise
     the stubs it was to settle stay hidden with a reason: `not found` (404; the parent comment
     was probably deleted) or `unexpected page`, or, when the run stopped, `rate limited`,
     `blocked`, `fetch error` or `logged out`. Any other error status (403) stops the run as
     `blocked`. After a stop, pages already in the cache still load; nothing new is requested.
   - **A removed comment is not a failure.** For a comment that no longer exists, old Reddit
     returns the post with "you are viewing a single comment's thread" (`div.infobar`), "there
     doesn't seem to be anything here" (`p.error`) and no comments. That link is recorded as
     `removed` ("Reddit serves nothing for them"), counted in the normal gap, not under
     `INCOMPLETE`; the page is cached but not saved. Two such pages were wrongly reported as
     `unexpected page` before 26 November 2026. The page means Reddit serves nothing for that
     comment to this account: the comment is gone, or its author may have blocked the account. It
     proves that only for the comment the page was requested for: links deeper down that the page
     was to cover as a shortcut (a top-level comment's page for "load more" links in its subtree)
     fall back to their own parent's page, within `--max-fetches`. A comment shown on the main page
     but empty on its own page was most likely deleted since; its replies still exist.
   - A top-level "load more" lists several hidden comments, each fetched on its own, so it keeps an
     outcome per id (`outcomes` in `--json`). The link counts once in the header, under its most
     serious outcome (a failure, then `budget`, then `removed`), so it is `removed` only when every
     id came back empty; its marker splits the counts, e.g. "[1 more replies not loaded; 1 replies
     removed: Reddit serves nothing for them]", and reply counts are per id.
   - Links still queued when `--max-fetches` runs out get the reason `budget`; a header line says
     how many, and that a rerun with a higher `--max-fetches` loads more (about 1 credit each,
     pages already read from the cache).
4. Pages are merged by comment id. A permalink page's root is already in the tree, so its new
   descendants hang where the page puts them. Depth comes from the merged tree, so no depth
   shifting is needed, and duplicates are dropped.
5. Render: coverage header, post, then a depth-first walk with two spaces per level. Anything left
   unfetched is marked where it hangs. If any stub was left by a failed fetch, the header's first
   line is `INCOMPLETE: N of M hidden-reply links not loaded (~R replies): <count> <reason>, …`,
   and the "Not a capture failure" explanation of the gap is left out. It ends "run the same
   command again after HH:MM" when the run stopped (exit 6), else "Rerunning will not load these"
   (exit 0). In `--json`, the reasons are `coverage.not_loaded` (failures only) and each left
   stub's `why` (also `removed`, `budget`); `coverage.stopped` holds the stop.

## --verify, --ids and --min-score

**`--verify`** fetches Reddit's own JSON for the thread after reading it,
`https://old.reddit.com/r/<sub>/comments/<id>/<slug>/.json?limit=500&raw_json=1` (plus `&sort=` when
not best; not redirected, so 1 of the allowance), 1
credit, cached like a page. **It covers the main page only:** like the HTML page, the JSON lists
the comments on the first page and puts hidden replies in `kind: more` entries (ids only), which
are not counted. So it checks that the parser read the main page completely; it cannot check the
hidden replies the script fetched. Every comment (`kind: t1`) in it must be in the output, except
those created after the main page was read, less a minute's margin: `created_utc` against the time
in Reddit's own `date` header for the main page (kept with the cache entry, so a cached page keeps
its real read time), and the local clock only when that header is missing. They appear after a
cached read, a `--wait` or a long read, and are reported as "posted after the page was read".
A missing comment whose nearest ancestor in the output has a hidden-reply link left unfetched
(budget or a failure; not a `removed` link) is "not verified", not a failure.
- All found: "Verified the main page against Reddit's own data: all N comments on it are in this
  output. Hidden replies are not covered."
- Some missing: the first header line is `VERIFY FAILED: K of N comments on the main page in
  Reddit's data are missing from this output: <up to 10 ids>`, the output is still written, and
  the exit code is 7.
- Logged in or not: a JSON listing's `data.modhash` is a token when logged in and empty when
  logged out (as for `communities`); an empty one counts as logged out (one new session at most,
  then exit 3), a missing one is accepted.
- On 26 November 2026 thread 1qjkotq showed 69 comments and Reddit's JSON served 33; the output had
  all 33. A large gap alone is spam removal, not a capture failure (up to 52% in threads about
  commercial services).

**`--ids`** writes `#<id>` after each author, and one header line gives the link pattern:
the thread's permalink, the id, then `/`.

**`--min-score N`** is an output filter: it prints comments with N or more points, every comment
by the poster (OP), comments whose score is hidden, comments with a hidden-reply marker under them
(so no marker disappears), and every parent above them; it implies `--scores`. Reading, the cache and `--verify` all work on the full set, and the header says
"Showing K of M comments read: … ; L left out." `--min-comments N` on `search` and `browse` drops
results with fewer comments and says how many.

## What each address costs

Reddit counts a redirect as a request, so an address it redirects costs two of the allowance of 100
per 10 minutes. Measured on 26 November 2026 as the rise in `x-ratelimit-used` per fetch (the first
four on thread 1snfnq9 by the coordinator, the rest by one `check` and six fetches in a row):

| Address | Reddit requests | Used for |
|---|---|---|
| `/comments/<id>/?limit=500` (bare id or short link: redirected to the full form) | +2 | thread main page, from a bare id |
| `/r/<sub>/comments/<id>/<real slug>/?limit=500` | +1 | thread main page, from a link with the slug |
| the same with `_` as the slug, or no slug | +2 | (no longer sent) |
| `/r/<sub>/comments/<id>/<real slug>/<comment>/?limit=500` | +1 | hidden-reply pages |
| `/r/<sub>/comments/<id>/<real slug>/.json?limit=500&raw_json=1` | +1 | `--verify` |
| `/search?q=…&type=link`, `/r/<sub>/search?…&restrict_sr=on` | +1 | `search` |
| `/r/<sub>/?limit=…` | +1 | `browse` |
| `/subreddits/search.json?q=…` | +1 | `communities` |
| `/api/me.json` | +1 | `check` |

So pass a thread's link, as search and browse print it: its main page then costs 1, and every
hidden-reply page uses the real slug (taken from the post's permalink, also on a cached page). The
cost line counts what the command used ("this command used 2 Reddit requests"): per fetch from
Reddit's counter when the previous response was in the same 10-minute block, else 2 for a redirect
and 1 for none. Pages cached under the old addresses are not reused: the cache is keyed by address.

## Exit codes

The last line on stderr is always `exit N: <meaning>` (from `run()`), for agents that lose `$?` to
a pipe or to zsh. 0 done (with "but the output is INCOMPLETE: rerunning will not load what is
missing" when that applies), 1 a bug, 2 usage or setup, 3 logged out, 4 Scrapfly or Reddit error,
5 login failed, 6 stopped early (with the rerun time), 7 `--verify` disagrees with Reddit's data.

The `convert <file.html>` subcommand (hidden from `--help`) converts a saved old.reddit.com page
offline, with no network, for debugging the parser.

## How search works

`https://old.reddit.com/search?q=…&sort=…&t=…&limit=…&type=link`, or `/r/<sub>/search?…&restrict_sr=on`,
through the same session. Results are `div.search-result-link`: `a.search-title`,
`span.search-score`, `a.search-comments`, `span.search-time time`, `span.search-author`,
`a.search-subreddit-link`, `div.search-result-body`. `--pages` follows the `after=` link. `limit`
up to 100 works. Permalinks are rewritten to www.reddit.com for citing. The body preview is its
first ~500 characters, cut at a word with "…" (in `--json` too). If page 2 or later is
limited, blocked or fails, the pages already read are kept and printed under an `INCOMPLETE` line,
and the command exits 6 (3 after a logout). A page with no results is never cached, so an empty
answer is always asked for again. With `--sub`, page 1 gets the same community check as `browse`
(a private, banned, quarantined or missing community exits 4 instead of showing no results).

Reddit's search filters pass through inside `q` unchanged. Checked on 26 November 2026, one
search each, every one of the 25 results matched: `title:obsidian`, `author:kaishi00`,
`flair:"New Model"` with `--sub LocalLLaMA` (quotes for a flair with spaces), `self:yes obsidian`
(no result had an outside link), and `subreddit:hermesagent memory`. Search results do show each
post's flair (`.linkflairlabel`), though the script does not print it.

## How browse works

`https://old.reddit.com/r/<community>/?limit=…` for hot, `/r/<community>/<sort>/?limit=…` for new,
top, rising and controversial, plus `&t=<period>` for top and controversial. Posts are
`#siteTable > div.thing.link`, with nearly everything in data-* attributes: `data-fullname`
(`t3_<id>`), `data-subreddit`, `data-author`, `data-score`, `data-comments-count`,
`data-timestamp` (ms), `data-url` (the link, or the permalink for a self post), `data-permalink`,
`data-nsfw`, `data-promoted`. The classes say `stickied` (pinned by the moderators), `self` and
`promoted` (an advert, skipped). Inside: `a.title`, `p.tagline time` (datetime and "4 hours ago")
and `span.linkflairlabel`. The next page is `.nav-buttons a[rel~=next]` with `after=t3_<id>`, the
same loop as search.

Surprises, from pages read on 26 November 2026:
- **A listing has no self-post bodies.** The expando is `expando-uninitialized` and loads on click;
  `data-cachedhtml` holds media embeds only. So `browse` prints the link of link posts and no body.
- **Pinned posts show only in hot**, at the top, and are not part of the ranking: `browse` lists
  them first, unnumbered.
- **A community that does not exist is not a 404.** Reddit redirects to its community search
  (`/subreddits/search?q=<name>`, status 200). `browse` reads that redirect as "does not exist".
- Private, banned and quarantined communities give old Reddit's interstitial pages, read as for
  threads (`refusal()`), with the same messages and exit codes. An age-restricted (NSFW) community
  redirects to old Reddit's `/over18` gate, reported as "age-restricted community (over-18 gate)",
  exit 4; the script never clicks through it.

**Every page is checked**, in `browse`, `search` and `communities` alike (`_read_pages`). A browse
page must be the community's own listing (status 200, `#siteTable`, still under `/r/<community>`);
a search page must be old Reddit's search page (`body.search-page` or `.search-result-listing`, so
an empty one counts); a communities page must be a JSON listing. Page 1 that is not: a refused or
missing community gets its message, else a 404, a 403 or an `unexpected page` (exit 4, the page
saved). A later page that is not: a 403 is a block (the run stops, exit 6, the page saved);
anything else ends the list with an `INCOMPLETE` line naming the reason (`not found`, or
`unexpected page` with the page saved), exit 0, and the pages before it kept. A valid page with no
"next" link is the normal end.

## How communities works

`https://old.reddit.com/subreddits/search.json?q=…&limit=…`, the JSON form of old Reddit's
community search. Its HTML page (`/subreddits/search`, `div.thing.subreddit`, `a.title` "r/X:
Title", `div.description`) and the search page with `type=sr` (`div.search-result-subreddit`) no
longer show subscriber counts: their only line is "a community for 6 years". The JSON still has
`display_name`, `subscribers`, `over18`, `public_description`, `subreddit_type`, and `data.after`
for the next page.

A JSON page has no logout form, so the logged-in check reads the page as a whole: logged in,
`data.modhash` is a 50-character token (checked 26 November 2026); logged out, it is empty. Only an
empty `data.modhash` with no community showing a true/false `user_is_subscriber` (the second sign:
null when logged out) counts as logged out: one new session per run at most, then exit 3. A
missing `modhash`, or missing or mixed `user_is_subscriber` fields, never count as a logout: the
page is used. An old Reddit HTML page with the logout form instead of JSON is an `unexpected page`;
one without it is a block (exit 6, the page saved). The cache blanks `data.modhash` like the other
tokens. Results are de-duplicated by name, and NSFW communities are marked.

## How login works

Run it only when `check` exits 3. Without `--force`, it runs `check` first and stops if the
session is logged in. Steps (ported from the lab's `reddit_login_unblock.py`):

1. **Read the password from the vault.** A short plain session with the vault opens
   `www.reddit.com/login/` (residential pool, US). Chromium's autofill ignores Reddit's shadow-DOM
   form, so the script adds a plain stand-in form, lets the vault fill it, and reads the value back.
   That read only works because the vault does not redact. The username comes from
   `PasswordManager.listCredentials`.
2. **Type it into an Unblock session.** `POST https://browser.scrapfly.io/unblock` lands on a
   working login form in about 10 s. Plain sessions get a reCAPTCHA, then "Too Many Requests",
   then a form that ignores typing. The script clicks each visible field and types with real key
   events and a 60-170 ms rhythm, then checks the typed lengths.
3. **Click the visible "Log In" button**, then poll up to 75 s for the `reddit_session` cookie.
   If the page asks for an emailed code, the command stops with exit 5: Kasey logs in by hand.
4. **Replace the vault's cookies.** It seals each reddit.com cookie as a `cookie` item; `expires`
   must be an integer, because a fractional one gets "Invalid JSON body". It deletes the old
   `reddit-cookie-*` items only once the new `reddit_session` is saved. Then it drops the saved
   scrape session and makes a new one from the fresh cookies.

## Measured results (2026-11-26)

Scored with the agent_browser project's `lab/score.py` against Reddit's own JSON:

| Thread | Comments served | Recall | Credits | Time |
|---|---|---|---|---|
| 1stz6gd (1 load-more, 1 continue) | 188 | 100% | 3 | 11 s |
| 1snfnq9 | 49 | 100% | 1 | 3 s |
| 1udesr1 | 223 | 100% | 1 | 5 s |
| 1ubz5h6 (1 continue) | 120 | 100% | 2 | 8 s |
| 1ro9lph (1 continue) | 88 | 100% | 2 | 7 s |
| 1vvv7iv (no reference; Reddit shows 576) | 554 output | n/a | 21 | 84 s |

Agent test drives the same day: a 643-comment thread cost 31 credits and a 588-comment one 24, so
threads over about 500 comments cost 20-30 unless `--max-fetches` caps them. `--max-fetches 5`
reads the top 500 comments plus the five largest hidden batches for about 6 credits.

Authors, order and nesting were 100% on all five references; the output is about the reference's
own size (6k-23k tokens). A new browser session costs about 15-20 credits.

## Sessions

The script makes a fresh logged-in session by itself, at most once per run, when Reddit sends the
saved one to its login page (see "The route"). It never makes one to get past a block. An agent
never needs to manage sessions; `check --fresh` forces a new one when Kasey asks for it.

## When the script breaks

The script depends on old.reddit.com's page layout, Reddit's login page and Scrapfly's session
handoff. Any of them can change without notice. The script may then fail outright, or worse,
finish normally with incomplete output. Treat any of these as a sign that it has broken:

- Comments with empty text or no author, or a post with no title.
- A search for a common word, or a browse of a busy community, returning nothing.
- Every thread failing with exit 4, hidden-reply pages reported as `unexpected page`, or `check`
  and `thread` disagreeing about being logged in.
- Credits per thread well above the cost table.

A large gap between Reddit's count and the output is not a sign by itself. In threads about
commercial services Reddit served as little as 48% of its displayed count, verified complete,
because of spam removal. When in doubt, read the thread with `--verify`.

**The known-good thread.** To tell a broken script from an odd thread, read
`uv run ~/.claude/skills/scraping-reddit/scripts/reddit.py thread 1snfnq9 --fresh` (without
`--fresh` it may come from the cache). On 26 November 2026 it gave 49 comments for 1 credit; a few
may have been deleted since, and those still show as placeholders. If that one looks wrong too,
stop. Do not retry in a loop, patch the script, or switch to another route. Tell Kasey what you
ran, what you expected and what came back, including the coverage header and the exit code.
Fixing the script is a separate job.

## Scrapfly limits

- **The account allows 5 requests at once, shared by everything on it:** every scrape and every
  open Cloud Browser, from every agent and tool. A sixth is refused with
  `TOO_MANY_CONCURRENT_REQUEST`.
- **A Cloud Browser session serves one request at a time.** The script reads Reddit through one
  logged-in session, so it uses one of the 5 slots and never more. It queues every Reddit request
  on the machine, one at a time, 1.5-2 s apart; parallel calls only wait, so run them one after
  another.
- **This is on purpose.** Fast or parallel requests from one account are what Reddit rate-limits
  and flags, and the queue leaves 4 slots free for other Scrapfly work. Do not speed it up by
  running several copies or by calling Scrapfly yourself.

## Traps

- `format=markdown:only_content` picked Reddit's sign-up box as the main content and dropped the
  thread. The Extraction API's `social_media_post` model returns the post and no comments.
- `/api/morechildren`, `/by_id` and `/api/info` return Reddit's 403 block page; that is why hidden
  replies are fetched by permalink. `/api/me.json` works through the scraper (used by `check`).
- Cloud Browser sessions and scrape calls share the account's 5 concurrent slots; a 6th is
  refused (`ERR::BROWSER::TOO_MANY_CONCURRENT_REQUEST`). The script retries throttling errors.
- Reconnecting to a plain Reddit browser session loses its tab; the script never reconnects, it
  hands sessions to the scraper instead.
- Unblock sessions end after `browser_timeout` (600 s for login) or 15 minutes with no connection.
- The Scrapfly MCP cannot use a vault, cannot pass `session=cb:`, and its vault-create tool puts the
  vault key into the model's context. Use this script, not the MCP, for anything logged in.

## Troubleshooting

- **Exit 3 right after a fresh session**: the cookies are dead. Run `login`.
- **Exit 5 from login**: run nothing more and tell Kasey. Reddit may want an emailed code, the
  vault's `reddit-main` password may be wrong, or Reddit's login page changed (the field and
  button lookups are `RECTS_JS`, `FIND_JS` and the "Log In" button text in the script).
- **"Reddit challenged the new browser session"** (exit 6): a datacenter address was flagged. Run
  the command again after the time printed; if it persists, the datacenter pool may be blocked for
  this account.
- **Exit 6**: Reddit is rate limiting or blocking, or a fetch failed part-way. The output so far is
  written; run the same command again after the time printed and it resumes from the cache. If the
  same command exits 6 three times, run `check` and tell Kasey: the datacenter pool may be blocked,
  or a logout may be showing as a block page.
- **Exit 7**: `--verify` found comments in Reddit's own data that are not in the output. The output
  is written, with the missing ids in the first header line. Tell Kasey: it means the reader missed
  something it should have read.
- **Exit 3 with output written**: the session was logged out part-way. Run `login`, then the same
  command; it resumes from the cache.
- **Exit 4 on a thread**: the message says which: "not found (Reddit status 404)" (deleted, or a
  wrong id), "a private / banned / quarantined community" (old Reddit's own page), "refused (403)
  by old Reddit's own logged-in page, with no reason given" (see the 403 list above), "could not
  open a new browser session", or "unexpected page".
- **Slow runs**: every Reddit request waits 1.5-2.1 s after the previous one, machine-wide. Two
  agents reading at once take turns.
