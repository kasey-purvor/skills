---
name: scraping-reddit
description: Reads whole Reddit threads (every comment, hidden replies expanded, as compact markdown with a coverage header), searches Reddit, lists a community's top or new posts and finds communities for a topic, logged in to Kasey's Reddit account through Scrapfly. Answers questions from Reddit in two modes, the Reddit researcher (5 to 10 threads, a few minutes) and Deep Research on Reddit (hundreds of threads triaged, read and counted). Use when reading a Reddit thread or post, searching Reddit, answering "what do people on Reddit say about X", running Deep Research on Reddit, or when given a reddit.com or redd.it link.
---

# Scraping Reddit

One script reads Reddit; `uv run` installs its dependencies on first use. Write every command out
in full, as below, and run each on its own.

```bash
uv run ~/.claude/skills/scraping-reddit/scripts/reddit.py search "hermes agent obsidian memory"     # 25 posts, 1 credit
uv run ~/.claude/skills/scraping-reddit/scripts/reddit.py search "memory" --sub hermesagent --sort top --time month --limit 50
uv run ~/.claude/skills/scraping-reddit/scripts/reddit.py browse LocalLLaMA --sort top --time month  # a community's posts, 1 credit a page
uv run ~/.claude/skills/scraping-reddit/scripts/reddit.py communities "obsidian notes"               # communities for a topic, 1 credit
uv run ~/.claude/skills/scraping-reddit/scripts/reddit.py thread "<permalink>" -o /tmp/<task>/t.md   # the link from search or browse: 1 of the allowance
uv run ~/.claude/skills/scraping-reddit/scripts/reddit.py thread 1stz6gd                             # a bare id works too, but costs 2 (Reddit counts its redirect)
uv run ~/.claude/skills/scraping-reddit/scripts/reddit.py thread "<permalink>" --ids --verify -o /tmp/<task>/t.md  # comment ids for citing; checked against Reddit's data
uv run ~/.claude/skills/scraping-reddit/scripts/reddit.py check                                      # logged in? exit 0 yes, 3 no; shows the allowance
uv run ~/.claude/skills/scraping-reddit/scripts/reddit.py login                                      # only after `check` says LOGGED OUT
```

Options:
- `thread`: `--sort best|top|new|controversial|old|qa`, `--scores` (points per comment), `--max-fetches N` (pages spent on hidden replies, default 30), `--fresh`, `--json`.
  - `--ids` shows each comment's id after its author, and one header line gives the link pattern for citing a comment.
  - `--verify` compares the output with Reddit's own data for the thread's main page (1 more credit); hidden replies are not covered. Exit 7 if they disagree.
  - `--min-score N` prints only comments with N+ points, the poster's, those with hidden replies marked under them, and their parents (implies `--scores`). Everything is still read; the header says how many were left out.
- `search`: `--sub NAME`, `--sort relevance|top|new|comments`, `--time hour|day|week|month|year|all`, `--limit` (up to 100), `--pages N`, `--fresh`, `--json`. Reddit's filters work inside the query: `title:`, `author:`, `flair:`, `self:yes`, `subreddit:`; for example `search 'flair:"New Model"' --sub LocalLLaMA`.
  - `--sort comments` puts the busiest threads first, and each result shows its comment count, so skip near-empty threads.
  - `--min-comments N` (also on `browse`) drops results with fewer comments, and says how many it dropped.
- `browse`: `--sort hot|new|top|rising|controversial` (default hot), `--time hour|day|week|month|year|all` (for top and controversial, default all), `--limit` (up to 100), `--pages N`, `--fresh`, `--json`.
- `communities`: `--limit` (up to 100), `--pages N`, `--fresh`, `--json`.
- `--wait` (all four): when Reddit's allowance runs out, sleep until it resets and carry on, instead of stopping with exit 6 (at most 2 waits, each up to 11 minutes).

Markdown goes to stdout (or `-o FILE`), progress and errors to stderr. Threads run from about 6k tokens (50 comments) to 25k (200) and 50k+ (500), so use `-o` for anything big and read the file in parts.

Pages read are cached for 6 hours, so running the same command again costs only the pages still missing. `--fresh` ignores the cache.

## Output

- **Thread**: a coverage header, then the post (title, subreddit, author, points, date, permalink, link or images, body), then comments as indented bullets, `- u/author [OP, collapsed]: text`, one indent level per reply depth, links and images kept.
- **Coverage header**: Reddit's displayed comment count, comments in the output (removed and deleted ones kept as placeholders), hidden-reply links expanded or left, and the credits spent. Reddit's count usually runs 1-12% above what it serves to anyone (removed, spam-filtered, deleted), and far more where spam removal is heavy. The header says so when nothing is left unfetched: that gap is not a capture failure. Anything still hidden shows in place as `[N more replies not loaded]`. If a page of hidden replies failed (blocked, rate limited, not found, an unexpected page, a fetch error, or logged out), the header's first line reads `INCOMPLETE: …` with the counts and reasons. It ends either "run the same command again after HH:MM" (exit 6) or "Rerunning will not load these" (exit 0). A link whose comment is gone shows as removed and counts in the normal gap. When `--max-fetches` ran out, a header line says how to load more.
- **Search**: numbered posts with title, permalink, subreddit, points, comment count, age, author, thread id, and the first ~500 characters of the body.
- **Browse**: the same, with flair and the link of link posts, but no body (community pages do not carry it). Posts pinned by the moderators come first, marked `[pinned]` and unnumbered: they are not part of the ranking.
- **Communities**: numbered communities with name, subscriber count, NSFW if so, link, and a one-line description.

## Costs

| Action | Credits | Time |
|---|---|---|
| `search` (per page) | 1 | ~3 s |
| `browse` (per page) | 1 | ~3 s |
| `communities` (per page) | 1 | ~3 s |
| `thread` | 1, plus 1 per page of hidden replies: usually 1-5 | 3 s to 90 s |
| `thread` over ~500 comments | 20-30 (643 comments took 31). `--max-fetches 5` reads the top 500 plus the five largest hidden batches for ~6 | up to 2 min |
| `--verify` | 1 more | ~3 s |
| `check` | 1 | ~2 s |
| The same command again within 6 hours | 0 for each page already read | |
| New browser session (automatic, when the saved one is gone or logged out) | ~15-20 | ~15 s |
| `login` | ~50-100 | 1-2 min |

## Answering a question from Reddit

**Ask Kasey which mode he wants before you start,** unless he has already said:

- **Reddit researcher**: one agent reads the 5 to 10 most relevant threads whole and answers with a link behind each claim; about 10 to 20 credits and 2 minutes. Follow [REDDIT-RESEARCHER.md](REDDIT-RESEARCHER.md). To keep the threads out of your own context, you can give the question to one general-purpose subagent on Sonnet instead, telling it to load this skill and follow that file.
- **Deep Research on Reddit**: hundreds of threads searched, triaged, read in bundles by agents, and counted; about 650 credits and an hour or more at Reddit's limit, so first check that no other session is using Reddit. Follow [DEEP-RESEARCH.md](DEEP-RESEARCH.md).

If you were handed a question with the mode already named, don't ask. Reading one thread Kasey has linked, or a quick search, needs no question either.

## Failure modes

| Exit | Meaning | Do |
|---|---|---|
| 0 | Done | |
| 2 | Bad arguments, or a missing API key or vault file | Fix the call; tell Kasey if the setup files are gone |
| 3 | Logged out: the vault's Reddit cookies stopped working (they last about 6 months). A logout part-way still writes what was read | Run `login` once, then retry; a thread resumes from the cache |
| 4 | Scrapfly or Reddit error: a deleted, private, banned, quarantined or age-restricted (over-18 gate) thread or community, a community that does not exist, or an outage | Read the message; skip it, or retry an outage later |
| 5 | Login failed (Reddit asked for an emailed code, or the form changed) | Stop and tell Kasey; do not retry in a loop |
| 6 | Partial: Reddit is rate limiting or blocking, or a fetch failed part-way. What was read is written, with an `INCOMPLETE` header | Carry on with other work; run the same command again after the time it printed |
| 7 | `--verify`: the output disagrees with Reddit's own data (header line `VERIFY FAILED`) | The output is written; tell Kasey, with the missing ids |

**`INCOMPLETE` can come with exit 0.** Reddit answered, but some hidden replies cannot be loaded, for example a hidden-reply page that is gone (404). The line then ends "Rerunning will not load these"; use what you have and say what is missing.

The last line on stderr is always `exit N: <meaning>`, so a pipe or a shell that loses the exit code (zsh has no `${PIPESTATUS[0]}`) cannot hide it. Sessions are handled by the script; see REFERENCE.md if you wonder how.

## Rate limits

Reddit allows the account **100 requests per 10 minutes**, in blocks aligned to the clock, shared by every agent using it. Every cost line shows what is left, for example "Reddit allowance: 63 of 100 requests left, resets 17:10; this command used 2 Reddit requests", and so does `check`. Reddit counts a redirect as a request, which is why a thread's link costs 1 and its bare id 2.

- When the allowance runs out, the script stops before Reddit refuses, writes what it has read with an `INCOMPLETE` header, prints "Reddit is limiting requests; run the same command again after HH:MM" with Reddit's own reset time, and exits 6; a 429 does the same. With `--wait` it sleeps until the reset instead.
- A "blocked by network security" page always stops it. Never make a new session or route around a limit or block.
- If the same command exits 6 three times, run `uv run ~/.claude/skills/scraping-reddit/scripts/reddit.py check` and tell Kasey. When you tell him about repeated exit 6 or an `unexpected page`, give him the path of the saved page the script printed (in `~/.cache/scraping-reddit/refused/`); it is safe to read, as its tokens are blanked.
- **If the Reddit account is ever warned or suspended, stop and tell Kasey.** Nothing may try to get around it.

## When Reddit or Scrapfly changes something

The script depends on old Reddit's layout, Reddit's login page and Scrapfly's session handoff, and can break without failing. Signs of that, and the known-good thread to check against, are in REFERENCE.md ("When the script breaks"). If it has broken, stop and tell Kasey what you ran and what came back; do not patch the script or route around it.

## Scrapfly limits

The Scrapfly account allows 5 requests at once, shared by everything on it, and the script uses one, queuing every Reddit request on the machine 1.5-2 s apart. Run Reddit commands one after another, never several copies at once, and never call Scrapfly yourself. Details: REFERENCE.md ("Scrapfly limits").

## Security rule

**Never put a page with a filled login form, its HTML or its accessibility tree into an agent's context.** Scrapfly's vault does not redact filled passwords: page JavaScript, the HTML and the accessibility tree all return the plaintext. `login` does the whole login inside the script and prints only outcomes. Never open Reddit's login page with the Scrapfly MCP browser tools, never print vault items or cookie values, and never pass the API key, vault key, password or cookies through the model.

Do not read Reddit with the Scrapfly MCP's `web_scrape` or `web_get_page`: they cannot use the login, and a logged-out page shows about 8 comments.

Background, the route, the state files, measurements and troubleshooting: [REFERENCE.md](REFERENCE.md).
