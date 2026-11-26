# Where each rule lives now, and where it would go

Working understanding, 25 November 2026. Checked the same day by three subagents (Opus, read only); their corrections are made below and their other findings are in the last section. Written to be checked by subagents against the files before anything is changed.

Scope: Org Assist only. The skills are under `/home/kasey/.claude/skills/`, the builder and reviewer definitions under `/home/kasey/.claude/agents/`, the hooks under `/home/kasey/dev_wsl/infrastructure/tools/claude-hooks/`. `AGENTS.md` and `docs/agents/domain.md` are Org Assist's. Line numbers were read on 25 November and will drift. Left out on purpose: the global instructions, Codex, the setup skill, the handbook's own chapters, and skills nobody loads.

## The frame

A rule about a link between two actors has to sit where both ends can read it. Where it does not, each end's file has its own copy. That is where most of the repetition comes from.

What reaches whom today:

| Text | Main agent | Builder, reviewers, verifier | Research agents |
| --- | --- | --- | --- |
| `AGENTS.md` | Always | Always (77 of 77 transcripts) | Always |
| The domain document and the trimmed context files | At session start, clear and compact, by the hook | Never (0 of 77) | Never |
| A skill | When it chooses to load it | When it chooses, or when its brief says | Rarely |
| An agent definition | No | Its own only | No |
| A brief | It writes it | Its own only | Its own only |

## Decided by Kasey so far

- `AGENTS.md` is the central place.
- The rules for writing a context file live only in the domain document, and the domain document must reach every agent, subagents included.
- Context files reach subagents by a hook, as they reach the main agent.
- Evidence: the builder posts its own test evidence; the main agent posts the final proof after merge; the verifier posts nothing and hands its screenshots to the main agent.
- A section on ticket updates can go in `AGENTS.md`.
- Instructions for briefs can go in `AGENTS.md`.
- Research on Codex runs on Luna. No change needed.
- How skills themselves get edited is outside this map (it is on DEV-13). The wrap-up skill should not propose edits to other skills unless asked: an explicit mode, not the default.
- The tickets table (who changes what on a ticket, and when) goes in `AGENTS.md`, because `linear` is loaded by choice and `AGENTS.md` is always there.
- Briefs: no general section on how to brief, and nothing on one-off subagents. The builder's definition tells the builder to take its work from the ticket (description and comments), so the brief only points: which tickets, which worktree and branch, where to stop. `AGENTS.md` may mention briefs but need not list their contents. Open edges: work that has no ticket, where the brief is the specification; and `AGENTS.md` line 52, which tells the sender to name the handbook chapters in the brief and would change if the builder reads them from the ticket's `Standards:` line.
- Tickets: the who-does-what comes out of `linear` and the builder definition and goes into one table in `AGENTS.md`. `linear` becomes the tool's manual.
- Context files: mechanical, and done last. The block in `AGENTS.md` stays for subagents. Hooks for subagents are looked at later.
- Git: stays in `AGENTS.md`, where it already is. The copies are stripped from the other files.
- Sections of `AGENTS.md` that are worth reusing in other repos are also kept as loose library entries in a new `v2` folder in the setup skill, for the next setup to pick up.

## Not decided

- The wording of anything new in `AGENTS.md`.
- Whether a brief is described in prose or given as a form to fill in.
- Whether link 1 is dropped as proposed, with each other link saying where the human comes in.
- How the hook reaches subagents on Claude Code (see link 7).

---

## Link 1. Withdrawn: the human is not one link

"The human and the main agent" was not a neat cluster. It held approvals, things done without asking, things reported and things recorded, each of which belongs to another link. Proposed on 25 November, not yet agreed: drop it as a link, and give every other link a line saying where the human comes in.

| Link | Where the human comes in |
| --- | --- |
| 2. The brief | Agrees which reviews are sent. A model other than the usual one only when they ask. |
| 3. The report | Settles any review finding that is left unfixed. |
| 4. Agent to a ticket | Chooses what starts and what is cancelled. Whatever they rule is recorded here. |
| 5. Reading a ticket | Nowhere. |
| 6. Writing context files | Says yes to every change. |
| 7. Reading context files | Nowhere. |
| 8. Git | Nowhere day to day. The gates are machines. |
| 9. Session to session | Hears only when two sessions cannot settle a clash between themselves. |

Where these rules are written today: `AGENTS.md` (house rules, the two step tables), `stream/SKILL.md` lines 25-30 and 50, `review-code-change/review-findings.md` lines 7-10, `linear/SKILL.md` line 66, `session-wrap-up/SKILL.md` lines 8, 15, 40 and 98. Two notes: `stream/SKILL.md` line 50 says reviews "start without asking" where `AGENTS.md` says to ask first; and the rule for what happens to a finding is written in both `review-findings.md` and `stream/SKILL.md`.

## Link 2. The main agent to a subagent: the brief

**What passes.** What this one job is: the target, the ticket, what to read, where to stop.

**Where it lives now.** No single place. Nine files hold part of it. Six are below; the other three are the receiving side (`against-ticket.md`, `bug-hunt.md`, `code-reviewer.md`), and `verify-frontend-change/SKILL.md` line 12 lists what its coordinator gives the verifier:

| File | What it says a brief holds |
| --- | --- |
| `AGENTS.md` line 52 | The handbook chapters, each by file |
| `review-code-change/SKILL.md` lines 14-17, 25-28, 34 | A table of what each reviewer's brief gives; the procedure file's name; the handbook chapters; the resolved target; the throwaway-copy rule ("say so in every brief") |
| `linear/SKILL.md` line 125 | The ticket's description and its comments |
| `stream/SKILL.md` line 50 | "An exact target and scoped brief" |
| Builder definition line 13 and 26 | The worktree, the branch, the tickets, the build order, any gates, what is authorised |
| `codex-dispatch/templates/build.brief.md` | The only real template, and it is for Codex builders only |

**Notes.**

- Naming the handbook chapters is written in six places (`AGENTS.md`, review skill twice, reviewer's file, builder definition, `to-issues`, `to-prd`) and was done in 1 of 15 builder briefs and 5 of 9 ticket-review briefs.
- Briefs carry what the subagent already has: of 15 builder briefs, 9 restated the credit rule, 9 the context-file rule, 9 the full check.
- 12 of 19 reviewer briefs said to load a skill; 11 named the procedure file; 8 carried the throwaway-copy rule.
- A Claude builder has no template; a Codex builder has one.

**Skills affected.** `review-code-change`, `stream`, `linear`, `codex-dispatch`, `to-issues`, `to-prd`; the builder definition.

**Would go.** `AGENTS.md`, Subagents section: what a brief holds, once.

## Link 3. A subagent back to the main agent: the report

**Where it lives now.** Each role's own file: builder definition lines 19 and 28; `review-code-change/against-ticket.md`, `bug-hunt.md` and `review-findings.md`; `verify-frontend-change/SKILL.md`. `AGENTS.md` lines 52 and 54 say what the main agent checks when a report arrives.

**Notes.** Little.

**Skills affected.** None.

**Would go.** Nowhere. It stays.

## Link 4. An agent to a ticket: status, decisions, evidence

**Where it lives now.**

| Rule | Written in |
| --- | --- |
| Record a decision, change of scope or blocker when it happens | `AGENTS.md` house rule "Decisions"; `linear/SKILL.md` lines 52 and 86; builder definition line 23; `session-wrap-up/SKILL.md` lines 58 and 91; `grill-with-docs/SKILL.md` line 92; `handoff/SKILL.md` line 15 |
| Who moves a ticket's status | `AGENTS.md` line 54; `linear/SKILL.md` lines 60-75; builder definition line 23; `stream/SKILL.md` line 27 |
| Who posts evidence | Builder definition lines 23 and 47; `verify-frontend-change/SKILL.md` line 36; `AGENTS.md` line 116. `linear/SKILL.md` line 85 says every ticket carries evidence, not who posts it |
| No other subagent changes a ticket | `AGENTS.md` line 54; both reviewer files; `code-reviewer.md` |

**Notes.**

- Recording decisions: seven places.
- Evidence: the builder definition says the builder posts it (line 23) and also that it posts only when assigned (line 47). Ruled: see "Decided".
- `linear` is both the tool's manual and the policy for tickets, and is the largest skill (4,133 words, 16 loads in three weeks).

**Skills affected.** `linear`, `stream`, `verify-frontend-change`, `review-code-change`, `session-wrap-up`, `grill-with-docs`, `handoff`, `to-issues`; the builder definition and `code-reviewer.md`.

**Would go.** A "Tickets" section in `AGENTS.md` for who may change what and when. `linear` keeps how.

## Link 5. A ticket to an agent: reading it

**Where it lives now.** `linear/SKILL.md` lines 108-125 (read the description and the comments: two calls); builder definition line 20; `review-code-change/against-ticket.md` line 15, which loads all of `linear` for this one fact; the Codex brief template line 19.

**Notes.** Four places for one fact.

**Skills affected.** `linear`, `review-code-change`.

**Would go.** The builder and the ticket reviewer read the ticket themselves (decided). `linear/SKILL.md` line 125, which tells the sender to pass the description and comments in the brief, says the opposite and goes.

## Link 6. An agent to the context files: writing

**Where it lives now.** The domain document, lines 19-41 (the table) and 58-103 (the formats). Copies and part-copies:

- `AGENTS.md` lines 22, 54 and 71-76.
- `grill-with-docs/SKILL.md` (14 lines mention it), `CONTEXT-FORMAT.md`, `ADR-FORMAT.md`.
- `improve-codebase-architecture/SKILL.md` lines 78-80.
- `session-wrap-up/SKILL.md` lines 8, 98, 102.
- `prototype/SKILL.md` lines 26, 31-34; `LOGIC.md` line 71; `UI.md` line 100.
- Builder definition line 19; `review-code-change/against-ticket.md` line 17; the Codex brief template lines 33-35.

**Notes.**

- The vocabulary entry's format is defined only in `grill-with-docs/CONTEXT-FORMAT.md`, yet the hook's code parses it.
- The ADR test is in the domain document and again in `ADR-FORMAT.md`, `grill-with-docs/SKILL.md` line 88, the wrap-up and `AGENTS.md` line 64. The architecture skill only points at it.
- The domain document reaches only the main agent, so `AGENTS.md` carries a sentence for subagents.

**Skills affected.** `grill-with-docs`, `improve-codebase-architecture`, `session-wrap-up`, `prototype`, `review-code-change`; the builder definition.

**Would go.** The domain document only (decided). Once it reaches every agent, the lines in `AGENTS.md` are copies too.

## Link 7. The context files to an agent: reading

**Where it lives now.**

- Main agent: the session-start hook (`context-inject.py`).
- Builder: definition line 18, a list of six things to read. Only the handbook chapters the brief names are to be read in full. Of the handbook's pitfalls chapter it asks only for the tool and machine traps at the end, not the whole chapter.
- Ticket reviewer: `review-code-change/against-ticket.md` line 17.
- Everyone: the domain document's "Reading them" (lines 50-56), `AGENTS.md` "Read the ones your task touches", `to-issues/SKILL.md` line 20.

**Notes.** The reading list is written in five places and exists as code in a sixth.

**Skills affected.** `review-code-change`, `to-issues`; the builder definition; the hooks repo.

**Would go.** The hook (decided). Open point: on Claude Code a hook at subagent start is untested for named subagents, and 43 of 77 subagents in Org Assist were research agents that would each pay about 7,000 tokens for context they do not need. The other route is one command the builder and the ticket reviewer run first. This needs a test before it is chosen.

## Link 8. An agent to git: worktree, branch, pull request, merge

**Where it lives now.** `AGENTS.md`: "Worktrees" and "Git and CI/CD" (about 1,000 words). Held by the three guard hooks, the commit hook, CI and GitHub. Copies: builder definition line 17 and three more lines; `codex-dispatch/SKILL.md` lines 81-89 and its brief template; `stream/SKILL.md` (three lines); `review-code-change/review-findings.md` (one line, line 7); `linear/SKILL.md` ("one branch, one pull request").

**Notes.**

- The hooks' messages call the first part of a branch name "area"; `AGENTS.md` calls it "user". Same thing, different word. One message cites a section of `AGENTS.md` that no longer exists.
- "A reviewer never edits the shared checkout" is in the coordinator's file (`review-code-change/SKILL.md` line 28), not in the two files a reviewer reads.

**Skills affected.** `codex-dispatch`, `stream`, `linear`, `review-code-change`; the builder definition; the hooks.

**Would go.** `AGENTS.md`, where it is. The hooks quote it.

## Link 9. Session to session

**Where it lives now.** `AGENTS.md` house rule "Other sessions" (line 21); `handoff/SKILL.md`. "A subagent leaves other sessions, pins and ticket states alone" is repeated in `stream/SKILL.md` line 42, `review-code-change/SKILL.md` line 27, `against-ticket.md` line 7, `bug-hunt.md` line 7, `verify-frontend-change/SKILL.md` line 12 (which covers only sending agents and ticket states, not other sessions), builder definition line 29 and `code-reviewer.md`.

**Notes.** Seven copies of a rule `AGENTS.md` already gives every subagent.

**Skills affected.** `stream`, `review-code-change`, `verify-frontend-change`.

**Would go.** `AGENTS.md`, where it is.

---

## A thread that crosses links 2, 5 and 7: the handbook

The chain is: `to-prd` records the chapters that apply; `to-issues` puts a `Standards:` line on each ticket; the main agent names those chapter files in the brief; the builder or reviewer reads them and says which it read. It broke at the brief in 14 of 15 builder briefs. Nobody has measured the other steps. Filed as DEV-15.

## Skills by how much they are touched

| Skill or file | Links |
| --- | --- |
| `review-code-change` | 1, 2, 4, 5, 6, 7, 8, 9 |
| `stream` | 1, 2, 4, 8, 9 |
| `linear` | 1, 2, 4, 5, 8 |
| The builder definition | 2, 4, 5, 6, 7, 8, 9 |
| `session-wrap-up` | 1, 4, 6 |
| `grill-with-docs` | 1, 4, 6 |
| `to-issues` | 1, 2, 7 |
| `verify-frontend-change` | 4, 9 |
| `codex-dispatch` | 2, 8 |
| `prototype`, `improve-codebase-architecture` | 6 |
| `to-prd`, `handoff` | 2 or 4 |

---

## What the check found (25 November 2026)

Three subagents checked every claim above against the files. 91 claims held. The wrong ones are corrected in place above. What follows is what they added.

### The counts were too low

| Rule | The map said | Counted |
| --- | --- | --- |
| What a brief holds | 6 files | 9 files in scope |
| Git rules copied into skills | 4 skills | 6 skills (`stream`, `linear`, `review-code-change`, `handoff`, `session-wrap-up`, `verify-frontend-change`) and both agent definitions |
| The context-file writing rules | `AGENTS.md` and 5 skills | `AGENTS.md`, 6 skills (add `stream/stream-ticket.md` line 54) and the builder definition |
| The reading list | 5 places | 8 places |
| Recording decisions | 7 places | 7 files, 10 lines (`stream` was missing from the list) |
| Reading a ticket's description and comments | 4 places | 4 files, 6 lines (`to-issues` line 16 and `linear` line 323 were missing) |

### Tickets: copies the map missed

- Recording a decision or blocker: `AGENTS.md` lines 54 and 118; `stream/SKILL.md` lines 49 and 51; `session-wrap-up/SKILL.md` line 68; `linear/SKILL.md` line 160.
- Status: `AGENTS.md` line 103; `linear/SKILL.md` lines 18-20, 23 and 76; `stream/stream-ticket.md` lines 10 and 57; `to-issues/SKILL.md` lines 59 and 76; builder definition line 47.
- No other subagent changes a ticket: `review-code-change/SKILL.md` line 27; `verify-frontend-change/SKILL.md` lines 12 and 47; `stream/SKILL.md` line 42; builder definition lines 28-29; `against-ticket.md` line 35; `bug-hunt.md` line 43; `code-reviewer.md` line 13.
- Posting the review on the ticket: `review-code-change/review-findings.md` line 15, which names nobody.
- Mostly the skill's own procedure, so only part is a copy: `session-wrap-up/SKILL.md` lines 58 and 91; `handoff/SKILL.md` line 15.

### Tickets: what stripping the "who" from `linear` would lose

The tickets table has no row for these, so they stay in `linear` as that tool's conventions, or the table gains a row:

- Only a human sets the kickback labels and the priority, and an agent keeps the kickback labels on an update (`linear` lines 34, 44, 54, 168). Stays in `linear`.
- An agent-created ticket goes into Backlog, is labelled `ai-added` and is assigned to "me" (lines 55, 57, 65, 74). Stays in `linear`.
- Todo is set at pickup, never ahead of time (lines 20, 72). Stays in `linear`.
- A scoped ticket with no obvious epic means asking the human; agents may open and close projects; a missing label means telling the human (lines 42, 56, 95, 96). Stays in `linear`.
- A pull request says `Closes <ID>` and each ticket carries its pull request number (line 84). Not in `AGENTS.md`. Stays in `linear`.
- Who may create a ticket. The table gains a row: the main agent; one from a review finding only on the human's yes (`review-findings.md` line 9); a subagent never files one (builder definition line 28).
- Who posts the review as a comment. The table gains a row: the main agent.

### Tickets: lines that contradict the new table and must change, not just go

- `linear/SKILL.md` line 125: the sender passes the description and comments in the brief.
- `linear/SKILL.md` line 76: an agent may handle In Review.
- `verify-frontend-change/SKILL.md` line 36: the verifier posts evidence "when assigned".
- Builder definition line 23 records a change of scope as a comment; `linear` lines 52 and 86 say it amends the description. Cutting the builder's line settles it.
- Done: `linear` lines 69 and 84 have the pull request say `Closes <ID>`, which moves the ticket to Done at the merge without anyone acting. A Done row of "after the final proof" cannot hold unless pull requests stop using a closing word. The stream ticket is Done at close with no proof (`stream/stream-ticket.md` lines 10 and 57).

### Sending a subagent: what the four builder lines leave behind

- Builder definition line 26 lets a builder commit or push only when the brief carries the human's authorisation. A brief that only points must still carry that, or every commit is blocked. The first new line now names it.
- Builder definition line 19 and `AGENTS.md` line 54 say an ADR change's wording comes "in its brief". The domain document (line 35) says "a ticket or plan the human approved". With a brief that only points, both lines change to match the domain document.
- The new chapters line dropped "add any the work plainly touches" (`AGENTS.md` line 52). It now keeps it.
- Builder definition line 25 repeats the new lines and merges into them. Line 18's last sentence loses its subject.

### Sending a subagent: the reviewer's side

- `review-code-change/SKILL.md` covers code-review briefs fully (lines 16-17, 25, 26, 28, 34). The verifier's brief is in `verify-frontend-change/SKILL.md` line 12, so review briefs live in two skills.
- Lines that depend on the brief: `against-ticket.md` 3, 11, 15, 19; `bug-hunt.md` 3, 5, 11; `code-reviewer.md` 9, 11.
- If the ticket reviewer takes its handbook chapters from the ticket, these change together: `against-ticket.md` line 19; `review-code-change/SKILL.md` lines 16, 26 and 45; `AGENTS.md` lines 48 and 52. Not yet ruled.
- A reviewer reads three files, counting `code-reviewer.md`. All three already say not to edit code (`against-ticket.md` 29, `bug-hunt.md` 29, `code-reviewer.md` 13). Only the throwaway-copy method is missing from them; it is in `review-code-change/SKILL.md` line 28.

### Sending a subagent and git: other copies the map missed

- Fix rounds: `AGENTS.md` lines 15 and 113 (the rule twice); `review-findings.md` line 7; `review-code-change/SKILL.md` lines 24 and 47.
- When reviews start: builder definition line 35; `review-code-change/SKILL.md` lines 24 and 29; `verify-frontend-change/SKILL.md` line 12.
- What happens to a finding: `AGENTS.md` line 124; `against-ticket.md` line 35; `bug-hunt.md` line 43; builder definition line 28; `verify-frontend-change/SKILL.md` line 47; `stream/SKILL.md` lines 29 and 57; `stream/stream-ticket.md` line 52; `review-code-change/SKILL.md` line 45.
- Handbook chapters: `AGENTS.md` line 39; `review-code-change/SKILL.md` line 45; `against-ticket.md` line 33; builder definition line 28; `to-issues/SKILL.md` line 24; `verify-frontend-change/SKILL.md` line 14 (the verifier picks its own).
- Git: `linear/SKILL.md` lines 21-23, 67-69, 84, 85; `handoff/SKILL.md` line 17; `session-wrap-up/SKILL.md` lines 102-103; `verify-frontend-change/SKILL.md` line 36; builder definition line 47; `code-reviewer.md` line 13.
- `handoff/SKILL.md` line 17 ("continues the same pull request … resumes the existing branch") and `session-wrap-up/SKILL.md` line 102 (lands in the stream's last unmerged pull request) contradict `AGENTS.md` line 185: a pushed branch cannot be updated. They need correcting.
- `AGENTS.md` repeats itself: lines 14 and 112, 15 and 113, and 124 against `review-findings.md`.

### Git: the hooks

- "area" is in the messages at `worktree-guard.sh` 53, 65, 80; `write-guard.sh` 77; `orient-gate.sh` 89; and in comments at `worktree-guard.sh` 21, `write-guard.sh` 12, `test.sh` 138.
- `orient-gate.sh` 110 cites a section of `AGENTS.md` that no longer exists. `worktree-guard.sh` 65 and 83 cite `CLAUDE.md` for a rule it does not hold.
- The suggested command names the folder `<id>`, which trips the guard's own reminder at line 86. `AGENTS.md` lines 91-92 give `<user>/<ticket-id>-<slug>` and `.claude/worktrees/org-123`.
- No hook checks the first part of a branch name.
- The tests check only two phrases, so rewording will not break them.

### Context files: copy or procedure, skill by skill

- **`grill-with-docs`.** Copies: `SKILL.md` line 54 (second sentence), 84, the three criteria in 88, the last sentence of 92. Stays: 64, 66, 82, 86-88 (when to offer an ADR), the first half of 92. Lines 44 and 48 hold rules the domain document lacks (one decisions file at the root; an ADR folder for each context).
- **`improve-codebase-architecture`.** Stays: the moments in 78, 79, 80. Copies: "on the human's yes" in 78 and 79, and 80's "skip ephemeral … self-evident". Its links in 78 and 80 go into the grill's format files and must be repointed.
- **`session-wrap-up`.** Copies: the last two sentences of 8; 77-80 except "list any others ready"; the bracket in 86; in 98 the tags, headline and indent rules and "Nothing is written without a yes". Stays: 32, 75, the route table at 84-92, asking at 96-98, and 102-103.
- **`prototype`.** Stays: `SKILL.md` line 26's rule (never change a repo document, even with a yes; stricter than the domain document) and line 31. Copies: the file list in 26, line 33, `LOGIC.md` line 71, `UI.md` line 100.
- **`stream`.** `stream-ticket.md` line 54, "the human says yes or no per line".
- **`review-code-change`.** Only the restated "approved in a session wrap-up" in `against-ticket.md` line 17. The reviewer's check that new lines are well formed and approved is its own and stays.
- **The builder definition.** Line 19's ban on writing is a copy and can go. Line 18's reading list stays until subagents are given the context.

### Context files: formats the hook's code depends on

| Format | Defined in |
| --- | --- |
| An entry line (date, tags, headline, named fields, indented detail) | The domain document, lines 69-100 |
| A vocabulary entry (`**Term**:` then `_Avoid_:`) | Only `grill-with-docs/CONTEXT-FORMAT.md` lines 12-22 |
| An ADR's title (the first `# ` line of each file in the root `docs/adr/`) | Only `grill-with-docs/ADR-FORMAT.md` lines 3 and 10 |
| `##` and `###` headings as section labels | Nowhere |

So the formats move into the domain document before the grill skill is trimmed.

### Context files: contradictions

- `grill-with-docs/ADR-FORMAT.md` line 25 adds a Status line ("superseded by ADR-NNNN"). The domain document says the top is rewritten and nothing is added underneath.
- `grill-with-docs/CONTEXT-FORMAT.md` line 28 asks for a "Flagged ambiguities" section the domain document does not allow.
- `prototype` keeps notes in a file inside the prototype's own folder. The domain document (line 33) says a new notes file needs asking first.
- The layout for a repo with several contexts is only partly ruled: the grill skill describes a vocabulary and an ADR folder for each context; the domain document allows only the vocabulary; the hook reads only the root.
- `AGENTS.md` lines 60-69 copy the domain document's file table, and line 64 restates the ADR test.
- The handbook's pitfalls chapter has its own copy of the line format at its top.
