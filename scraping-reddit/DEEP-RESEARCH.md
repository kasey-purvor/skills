# Deep Research on Reddit

A pipeline over hundreds of threads: plan many searches, keep every post they find, triage all of
them with agents, fetch every shortlisted thread, have agents read them in bundles and draft the
answer topic by topic, then write the answer with counts and links. Use it only when Kasey has
chosen this mode (see SKILL.md).

`deep_research.py` does every mechanical step; you make the decisions and run the agents. Every
step skips work already on disk, so any step can be rerun.

**The research folder**, written `<research-dir>` below, is one folder per question:
`docs/research/<topic>/` in the project the question belongs to, or
`/home/kasey/dev_wsl/docs/research/<topic>/` when it serves several projects (read that folder's
`README.md` and `AGENTS.md` first). Never inside the skill folder. Inside a git repository, add
`searches/`, `threads/`, `read/in/` and `answer/in/` to its `.gitignore`: they are bulk (the first
run's `threads/` held 545 files) and can be rebuilt; the rest is small and worth keeping.

Every command is written out in full. Run each on its own, one at a time; shell variables do not
carry between commands, and the last stderr line is always `exit N: <meaning>`.

## Before you start

- **Reddit's allowance.** Reddit allows the account 100 requests per 10 minutes, shared by every
  session using it, and this pipeline uses the whole of it for an hour or more. Check that no other
  session is reading Reddit (ask Kasey if unsure), then run
  `uv run ~/.claude/skills/scraping-reddit/scripts/reddit.py check`: with nobody else reading it
  shows close to 100 left. `--cap 90` (the default) leaves another session 10 per block.
- **Expect** (the first run, OpenClaw vs Hermes Agent, 26-27 November 2026): 74 searches;
  4,020 posts found, 3,616 relevant; 2,278 triaged by 20 agents; 510 shortlisted; 545 threads on disk
  (the 510 and a measuring sample), 484 of them fetched in 520 requests over 71 minutes in the run
  that finished; 35 reader bundles, about 2.2 million tokens, one reading agent each. Credits are
  about 1 per Reddit page: roughly 75 for the searches, 53 for the sample, 520 or more for
  fetching, so about 650 in all.

## Stages

`status` shows every stage as `[done]` or `[to do]`, and a `Next:` line.

| Stage | You decide | The script does |
|---|---|---|
| 1. Plan | The question, relevance, topics, claims, searches; the instructions' question-specific parts | `init`, `instructions` |
| 2. Search | Nothing, unless a search fails | `searches` |
| 3. Measure | Whether the scope is right | `posts`, `sample` (optional), `measure` |
| 4. Triage | Whether the pilots agree well enough | `triage-prep`, `triage-check`, `shortlist`; triage agents label |
| 5. Fetch | Which priorities to read (1, or 1 and 2) | `fetch` |
| 6. Read | Nothing more | `read-prep`, `read-check`; reading agents summarise |
| 7. Draft | Nothing more | `draft-prep`, `draft-check`; drafting agents write each lane's part |
| 8. Answer | Everything in the answer | `status` gives the counts and what was not covered |

### 1. Plan

```bash
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py init --dir <research-dir>
```

Fill in `<research-dir>/research.json`:

- `question`, and `tools`: the products or options compared (`other` is added for you).
- `relevant`: the communities, community-name fragments and a pattern that mark a post as on the
  subject. Leave all empty to keep every post.
- `topics` (name and what it covers, 6 to 10 of them) and `claims` (id and text, may be empty):
  the vocabulary the triage agents label with and the checks validate.
- `lanes` (optional): the topic order for reader bundles and answer drafts; a thread joins the
  first lane among its topics, and `read.fallback_lane` takes threads with none.

Fill in `<research-dir>/queries.tsv`: one search per line, `id<TAB>query`, optionally followed by
`<TAB>options` as for `reddit.py search` (`--sub`, `--sort`, `--time`, `--limit` up to 100,
`--pages`). Plan widely: the first run used 74 searches, across phrasings, each product's own
communities and general ones, mostly `--time year --limit 50` or `--limit 100`. Reddit's filters
(`title:`, `flair:`, `self:yes`) work inside the query.

Then write the three agents' instructions, and fill in every `[[FILL: …]]` part of each:

```bash
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py instructions --dir <research-dir>
```

It writes `triage/INSTRUCTIONS.md`, `read/INSTRUCTIONS.md` and `answer/INSTRUCTIONS.md`, with the
topics, tools, claims and check commands already in. The `[[FILL]]` parts are what only you know:
who the research is for, what to drop, what makes a post priority 1, what the researcher wants to
know. An existing file is left alone. After changing `research.json`, run it again with `--force`:
it rewrites the files and keeps each old one, with the parts you filled in, as
`INSTRUCTIONS.md.bak-<time>`, so copy your filled-in parts across. The prep steps refuse while a
file still has `[[FILL]]` parts.

### 2. Search, and 3. Measure

```bash
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py searches --dir <research-dir> --wait
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py posts --dir <research-dir>
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py sample --dir <research-dir> --wait
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py measure --dir <research-dir>
```

`searches` takes about 1 request per results page; run it in the background. `posts` writes every
post once, with the searches that found it. `sample` is optional: 8 threads per comment-count
bucket, to estimate the reading. Read `stats.md`: if the relevant posts are far fewer than
expected, add searches (new ids) and rerun `searches` and `posts`.

### 4. Triage

Before `triage-prep`, `status` must show `[done] searches` and `[done] posts`; it refuses
otherwise, naming what is missing (`--partial` overrides, for a deliberate partial run).

```bash
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py triage-prep --dir <research-dir>
```

It writes 20 batches (posts with 10+ comments or a 2,000+ character body; see `research.json` →
`triage`) and a 15-post calibration set. Run the **pilots** first: triage agents for `b01` to
`b04`, each also labelling the calibration posts. Then check them and read how well they agreed:

```bash
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py triage-check --dir <research-dir> b01 b02 b03 b04
```

If they disagree on many calibration posts, make `triage/INSTRUCTIONS.md` clearer before going on.
Then run triage agents for all the other batches, check them all, and write the shortlist:

```bash
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py triage-check --dir <research-dir> all
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py shortlist --dir <research-dir>
```

A post labelled by several pilots takes the majority label.

### 5. Fetch

```bash
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py fetch --dir <research-dir> --wait
```

Run it in the background: about an hour for 500 threads. It reads each thread by its full
permalink (1 request, not 2), spacing page loads 6 to 8 seconds apart and leaving 10 of every 100
for other sessions (`--gap`, `--jitter`, `--cap`). With `--wait` it sleeps through each limit, up
to 12 times (`--max-waits`), each at most 11 minutes. A thread the run stopped inside is never
saved. A thread Reddit no longer serves (deleted, private) is skipped, listed in `fetch.jsonl`, and
not asked for again (`--retry-skipped` retries). `--priority 2` also fetches the priority-2 threads.

### 6. Read

Before `read-prep`, `status` must show `[done] fetch`: every shortlisted thread fetched or
skipped. It refuses otherwise, naming the threads (`--partial` overrides).

```bash
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py read-prep --dir <research-dir>
```

It renders every fetched thread in compact markdown and packs them into bundles of about 65,000
tokens by lane, and writes `read/coverage.csv` (comment counts, dropped bot comments and
placeholders, hidden-reply links left, images not viewed) and `read/not_read.json` (shortlisted
threads not on disk, with why). Run a reading agent for every bundle, then:

```bash
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py read-check --dir <research-dir> all
```

### 7. Draft

Before `draft-prep`, `status` must show `[done] read`: every bundle summarised. It refuses
otherwise (`--partial` overrides).

```bash
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py draft-prep --dir <research-dir>
```

It writes one input per lane, `answer/in/<lane>.md` (that lane's summaries, each under its
thread's id, link and date), and `answer/lanes.json`. Run a drafting agent for every lane, then:

```bash
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py draft-check --dir <research-dir> all
```

Each draft lists, for every view, the threads that support it and those that contradict it, as
links; a view's count is the number of threads listed, so every count can be checked.

### 8. Answer

```bash
uv run ~/.claude/skills/scraping-reddit/scripts/deep_research.py status --dir <research-dir>
```

Write `<research-dir>/answer.md` yourself, from the lane drafts in `answer/` and this `status`.
It must contain:

- **The question**, and a direct answer in a few sentences.
- **The findings, topic by topic**: each view with its count of threads and their links, copied
  from the drafts. A view found in several lanes is merged, and its threads counted once. Where
  people disagree, and how views changed over time, with dates. A few quotes with comment links.
- **Coverage**, from `status`: searches run (and any that failed), posts found and relevant,
  triaged, shortlisted, fetched, skipped, read, drafted.
- **What was not covered**: shortlisted threads not read (skipped or not fetched), threads with
  hidden-reply links left, images and outside links not viewed, priorities not read, and the gap
  between Reddit's comment counts and what it serves (removed and spam-filtered comments).
- **How it was made**, in two lines: the searches, the triage, what was read, the dates.

## The agents

Every agent is a **general-purpose agent, model Sonnet, run in the background**; you are told when
each finishes, then run the check. Give each exactly its instructions file and its one input file.

| Agents | Given | Writes | How many at once |
|---|---|---|---|
| Triage, one per batch | `<research-dir>/triage/INSTRUCTIONS.md` and `triage/in/<batch>.md` (the pilots also `triage/in/calibration.md`) | `triage/out/<batch>.jsonl` | the 4 pilots together; then all the other batches together (16 in the first run) |
| Reading, one per bundle | `<research-dir>/read/INSTRUCTIONS.md` and `read/in/<bundle>.md` | `read/summaries/<bundle>/<thread id>.md` | up to about 18 together, as in the first run |
| Drafting, one per lane | `<research-dir>/answer/INSTRUCTIONS.md` and `answer/in/<lane>.md` | `answer/<lane>.md` | every lane together (10 or fewer) |

None of them reads Reddit, so they do not touch the allowance. Their tasks, with the names filled in:

> Read `<research-dir>/triage/INSTRUCTIONS.md` and follow it. Label every post in
> `<research-dir>/triage/in/b05.md` [pilots: and in `<research-dir>/triage/in/calibration.md`].
> Write your output to `<research-dir>/triage/out/b05.jsonl`.

> Read `<research-dir>/read/INSTRUCTIONS.md` and follow it. Your bundle is
> `<research-dir>/read/in/r07.md`; write the summaries under `<research-dir>/read/summaries/r07/`.

> Read `<research-dir>/answer/INSTRUCTIONS.md` and follow it. Your lane is `security`: your input
> is `<research-dir>/answer/in/security.md`; write `<research-dir>/answer/security.md`.

## Resuming, and when it is finished

**In a new session**, run `status` and continue from the first stage it shows as `[to do]`; its
`Next:` line says what to run. It also shows unfilled `[[FILL]]` parts, the pilots' agreement,
and whether the lane drafts and `answer.md` exist.

- **Exit 6** (Reddit's limit, a block, or a fetch failure): run the same command again after the
  time it printed, or add `--wait`. Searches and fetch carry on from what is on disk, mostly from
  the 6-hour page cache. A partial search or thread is never saved.
- **Exit 3** (logged out): run `uv run ~/.claude/skills/scraping-reddit/scripts/reddit.py login`,
  then the same command.
- **Exit 8** (the files are unfinished or wrong): finish or fix what the message names, usually by
  rerunning that batch's, bundle's or lane's agent, then run the check again.
- **An interrupted agent**: start it again with the same task. Triage and drafting agents rewrite
  their output; reading agents keep the summaries already written.
- `triage-prep`, `read-prep` and `draft-prep` refuse to overwrite files agents may be using; use
  `--force` only before any agent has started.

**It is complete** when `status` prints `COMPLETE: every stage is done.`: every planned search run,
posts merged, every triage batch checked, the shortlist written, every shortlisted thread fetched
or skipped, every bundle summarised, every lane drafted and checked, and `answer.md` written.

## Not settled yet

From the first run, these were still being tried and are not part of this procedure:

- **Structured claim rows** (one JSON row per claim instead of a summary) were piloted and set
  aside.
- **Reading priority-2 threads in a second wave** was started by hand. `fetch --priority 2` and
  `read.priority: 2` in `research.json` cover the mechanics; how to weigh them in the answer is
  open.
