---
name: session-wrap-up
description: Review a session's transcript for worthwhile, durable rulings, traps, vocabulary terms and corrections to the repo's instructions. Propose only those that earn a place in the relevant docs; a review may yield no proposals. Use at a stream's close, before a handoff, after `to-issues` has published a plan's tickets, or when the human asks to review a session for decisions and traps. On request it also checks the repo's context files for lines that have gone stale. Also offer it, in one line, when the human signals they are wrapping up (wrapping up, closing, done for today, signing off); start it only on a yes.
argument-hint: "Optional: 'skill edits' to also look for corrections to skills; 'stale check' to also check the context files against the repo"
---

# Session wrap-up

Preserve only what will materially help future work: durable rulings, non-obvious traps, terms the vocabulary lacks, and lines in the repo's instructions proved wrong. There is no quota for proposals or destinations. If nothing qualifies, say "No durable additions warranted" and stop without an approval prompt.

## When

- At a stream's close: step 3 of the `stream` skill's close checklist runs it.
- Before any handoff: the `handoff` skill offers it first.
- After `to-issues` has published a plan's tickets: that skill offers it in one line. Not earlier in planning: never after a grill or a requirements document alone.
- When the human signals they are wrapping up ("wrapping up", "closing", "done for today", "signing off"), in any session, stream or not: offer it in one line, once. Start it only on a yes.
- When the human asks.

Otherwise never on your own initiative. A no or a "not now" just drops it: the review can run later on that session's transcript with `--file`.

## Read the session, not your memory

Your memory of a long session is compressed and drifts; the transcript does not. Run the bundled script and work from its output:

```bash
python3 -I ~/.agents/skills/session-wrap-up/scripts/extract-session.py --latest --out <scratchpad>/session.md
```

- `--latest` reads this Claude Code session and every subagent of it. `--codex` reads the newest Codex session started in this directory, and its subagents. The script's header says where each tool keeps its transcripts.
- **Codex builders:** a lane built through `codex-dispatch` has its own rollout, `rollout-<time>-<thread id>.jsonl` in Codex's sessions folder; the launcher prints the thread id. When the stream used Codex builders, read each rollout with `--file <rollout>`. There, a `USER` turn is the orchestrator's brief to the builder, not the human's words.
- `--file PATH` reads any one transcript instead.
- **At a stream's close**, also read the stream ticket's comments: every decision the human made is logged there. Earlier sessions of the stream are not re-read unless the human asks; one whose review was declined can still be reviewed with `--file`. A session already reviewed is never reviewed again, so a `seen` count is never bumped twice for one session.

The script first prints a `reading …` line naming the transcript it chose and why. With `--latest` or `--codex`, check that line names your own session before you trust the output. Always run Python as `python3 -I`. Write the output to your scratchpad, never into a repo.

In the output, `USER` is the human, word for word, messages typed mid-turn included. `AGENT-MSG`, `PEER-MSG` and `PARENT` are other agents, never the human, and a compaction summary is cut to one marker line for the same reason. Tool errors seen more than once are counted near the top: a repeat is a trap worth a look. Each subagent has a part at the end, holding only what the main session never saw of it. To see one subagent in full, read its transcript with `--file`. The script's header says what else is kept and what is cut.

**What the extract holds.** The script reads the whole transcript on disk, which compaction never shortens, so everything said before a compaction is there in full. It keeps the human's words whole, the agent's own text whole, one line for each tool call, every tool error, and every report another agent sent back, whole. It drops what tools printed, system reminders and skill text. The human's words are a small share of it: in one long session the extract was half the agent's replies, a quarter subagents' reports, a tenth the human's words and a tenth tool-call lines.

**Read it in slices.** The file-reading tool takes about 25,000 tokens in one call, which is about 500 lines of an extract. Read the extract in slices of that size, in order, from the line you start at to the last line. A refused read means the slice was too big. It does not mean the extract will not fit: the size line says that.

**A session that was wrapped up before.** A session carries on through every compaction as one transcript, so it may have been wrapped up already. Search the extract for an earlier `[Skill: session-wrap-up]` line. If an earlier wrap-up was finished, start reading where it ended, and tell the human which point you started from. One that was declined or left unfinished does not count: start before it. What is still in your own context since the last compaction is the transcript itself, not a memory of it, so that part need not be read again.

**Will it fit?** The script's last line gives the arithmetic: this session's context, plus the extract, as a share of the window. Read the extract yourself by default. When that total is over 75%, tell the human the figure and offer a reader instead. It takes several minutes, so send one only on a yes. If the total will not fit at all, say so and let the human choose; never compact on your own.

**Sending a reader.** One subagent on Opus at extra-high effort. It finds candidates and changes nothing; you still do the selecting, checking, routing and asking. Give it the extract's full path, the layout of the file as described above, and the kinds under "Look for candidates" below, copied word for word. Tell it to:

- read the whole file in order, first line to last, and nothing else: no skimming, no searching in place of reading, no repo files and no tickets;
- be inclusive, since you filter: a doubtful candidate goes in marked "unsure", and one the session already recorded goes in marked "already handled";
- read the long reports from builders and reviewers as closely as the human's words, because a trap is often one line inside one;
- return one numbered list in the order of the file, each candidate with its kind, what happened, the timestamp, the line number and the human's exact words;
- end with the number of reads it made and the last line it read, and never quote a secret.

## Look for candidates

For each one, say what happened in plain words and which moment in the session it came from (the timestamp, or the human's own words).

1. **Rulings: what the human decided that later work must follow.** The human's words, not an agent's suggestion that nobody answered.
2. **Traps that cost time in this repo:** a hook that bit, a flaky test, a command that must run from a certain place.
3. **Traps in a tool or a machine:** Claude Code, Codex, Linear, a scraping or search service, git and GitHub, the machines.
4. **Instruction gaps or errors in the repo:** instructions in the repo's own files that this session demonstrated were missing, ambiguous or wrong. A gap in a skill is not a candidate unless the human asked for skill edits (see "Skill edits, only when asked").
5. **Decisions, changes of scope and blockers that never reached their ticket.** This is the second chance to record them.
6. **Lines in the repo's agent instructions that this session made untrue or out of date:** a command, an environment, a rule or a part of the stack changed, or the setup has stopped fitting the project (it is about to go live, for example).
7. **Terms the vocabulary lacks or has wrong:** a word for something in the product that the human settled or corrected in this session, including a word they said not to use, when `CONTEXT.md` has no entry for it or its entry says otherwise.

Builders report their traps at the end of their final reports (what bit, the fix, roughly how long it cost). Those reports are kept whole where the main session received them, as `AGENT-MSG`. A final report that never arrived is kept in that subagent's part at the end.

## Select before proposing

An observation earns a proposal only if it adds specific, durable information that changes a future decision or prevents a concrete failure, and fits the destination's purpose. Being applicable across repos is not enough.

- Skip ordinary competence advice, routine agent inattention, session narratives, and reminders to follow existing instructions. Do not turn every mistake into a new rule.
- Keep ticket status, completion evidence and ticket-specific decisions in the tracker. A ruling earns a line only when it establishes an enduring repo policy or domain rule that is missing from the repo docs, or when it settles a review finding that a reviewer could raise again on another change. Give the second kind the tag `review`.
- Repo pitfalls must describe a specific repo constraint or trap and a verified way to avoid it.
- For a trap line in the handbook's `topics/pitfalls.md` (traps in shared tools and machines), require a specific, observed tool or machine behaviour, its trigger and consequence, and an actionable workaround useful across repos. General workflow advice such as "check linked evidence" does not qualify. A demonstrated hidden tool constraint can qualify on its first occurrence.
- Check existing guidance before proposing an addition. Do not rephrase what is already covered or move a rejected proposal elsewhere just to retain it. Uncertain value is a reason to omit it, not to ask the human to filter it.

## Check what is already there

Read `CONTEXT.md`, `docs/rulings.md`, `docs/pitfalls.md`, the ADRs in `docs/adr/` and the tool and machine sections of the handbook's `topics/pitfalls.md` (in the `dev-standards-handbook` skill). A repo set up before the rulings file was renamed still has it as `docs/decisions.md`: use the file the repo has.

Then look for these four cases. For each, propose what the repo's `docs/agents/domain.md` rules (for a handbook line, what the top of `topics/pitfalls.md` rules):

- a ruling an ADR already holds;
- the same qualifying trap again;
- a ruling that reverses an earlier line;
- an existing trap line whose trap this session shows is now fixed at the source (a hook, a script, a preflight step).

Only a line that carries `seen:` may be deleted.

## Route

| Found                                                                     | Goes to                                                                                              |
| ------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| A ruling                                                                  | `docs/rulings.md`. If it passes the ADR test in the repo's `docs/agents/domain.md` (the `docs/adr/` row of its table of files), offer an architecture decision record (ADR) instead |
| A term the vocabulary lacks or has wrong                                  | `CONTEXT.md`, as an entry in the shape the repo's `docs/agents/domain.md` gives                      |
| A qualifying repo-specific constraint or trap                             | `docs/pitfalls.md`                                                                                   |
| A qualifying trap in a shared tool or machine                             | the handbook's `topics/pitfalls.md`, under its tool's heading                                            |
| A wrong instruction in the repo                                           | a proposed edit to that file                                                                         |
| A decision, change of scope or blocker its ticket does not record         | that ticket                                                                                          |
| A line in the repo's agent instructions that is now untrue or out of date | a proposed edit to that line. Where the setup itself no longer fits the project, propose running the `set-up-sdlc` skill again |

Give a lesson one destination, not several. Routing does not rescue a candidate that failed selection.

## Skill edits, only when asked

By default this review proposes nothing for a skill's file. A lesson whose only home would be a skill is left out; do not move it into a pitfalls file to keep it. The one exception is a trap line for the handbook's `topics/pitfalls.md`, as above.

When the human asked for skill edits on invoking this skill, in any words, add one kind of candidate: an instruction in an existing workflow skill that this session demonstrated was missing, ambiguous or wrong. Merely failing to follow adequate instructions does not qualify. Read the skill, and the procedure it refers to, before deciding there is a gap. Propose a targeted correction to the owning `SKILL.md` or referenced procedure, naming the instruction. Give a reader this kind as well.

## Stale check, only when asked

When the human asks for a stale check, in any words, also find what in the repo's context files no longer matches the repo, whoever caused it. They may ask for it alone, with no session to review.

Send one subagent on Opus at extra-high effort, with fresh eyes: give it the repo's folder and nothing from the session. It changes nothing and runs only commands that read. It reads each context file that the repo's agent instructions list against the repo as it stands, and reports each line that is no longer true, with its proof: the file it read or the command it ran. For example:

- a command, path, check or table row in the agent instructions or the README that the repo no longer has;
- a term the code or another context file uses differently, or a word to avoid that is in use;
- an ADR or a ruling that the code goes against, or that a later ruling reversed without saying so;
- a trap that is now fixed at its source.

Not yet built is not stale. What it suspects but cannot prove is marked "unsure".

Check each finding yourself, then propose what survives in the same message, under its own heading. Where code goes against an ADR or a ruling, ask the human which of the two is wrong. If nothing is stale, say so.

## Ask, line by line

Only if proposals survive selection, send one short message, grouped by destination. Each item is a proposed line or vocabulary entry in the shape `docs/agents/domain.md` gives, a targeted instruction edit, or a proposed deletion, numbered so the human can answer "1 yes, 2 no…". That document rules on a line's tags, its headline and where its detail goes. State what useful new information each adds and why it belongs there. Write it in plain English and gloss every ticket id and file name the first time. Anything the human declines is dropped.

## Write

- **Repo changes** (rulings, pitfalls, vocabulary entries, instruction fixes and deletions) land in one pull request of their own, so they are easy to identify. Its body lists each approved change under "Approved in a session wrap-up on <date>", so a reviewer can see the human said yes. If a reviewer is sent at the change, give it the same list in its brief: the review comes before the pull request exists.
- **Handbook lines, and any skill edits the human asked for,** land as one commit in the skills repo (`~/.agents/skills`). Commit only your own lines, and never push: a push is the human's, from their own profile.

## Never copy a secret

Transcripts contain keys, tokens and passwords. Never quote one, in the message to the human or in a line. A pitfall about a credential names where it lives (the secret's name, the file), never its value.
