# Version 2 of the agent setup: the design

Written 26 November 2026, from two days of decisions by Kasey, and corrected the same day after an agent with no knowledge of the conversation read it cold. This is the one document that says what version 2 is.

It says what the setup should look like. It does not say what to do next: the list of work, and its tickets, come from comparing this with what exists today.

"The setup" means the shared skills, the builder and reviewer definitions, the hooks, the Linear settings, and the files a repo gets: its `AGENTS.md` and its domain document (`docs/agents/domain.md`).

Where a point is marked **(not yet confirmed)**, Kasey has not said yes to it. Section 9 lists them all.

## 1. What version 2 is

One thing, in three parts.

| Part | What it is |
| --- | --- |
| 1. The core | The sections of a repo's `AGENTS.md`, and the domain document, that are the same in every repo |
| 2. The shared pieces | The skills, agent definitions, hooks and Linear settings, holding no copy of a rule the core holds |
| 3. The setup skill | Puts the core into a repo and helps write the rest of that repo's `AGENTS.md` |

They are one thing because each depends on the one before. Once a skill stops stating a rule, it only works in a repo whose `AGENTS.md` states it. So the core is what the shared pieces rely on, and the setup skill is what guarantees a repo has the core.

Org Assist is the first repo to get version 2, and the place it is proved. No other repo is in scope, and there is no backward compatibility to keep. The same skills are used in other repos. Those repos lose the rules that move, until they are set up again. Kasey accepts that.

## 2. The fact the design rests on

Each place reaches different readers.

| Text | Who has it |
| --- | --- |
| The repo's `AGENTS.md` | Every agent and every subagent, always |
| The domain document and the trimmed context files | The main agent only, put there by a hook when a session starts |
| A skill | Whoever chooses to load it, while they use it |
| An agent definition | That one kind of subagent |
| A brief | One subagent, for one job |
| A ticket | Whoever fetches it |

"The trimmed context files" are the repo's vocabulary, decisions, pitfalls and ADR titles, and the handbook's shared pitfalls, cut down to their headlines. An ADR is an architecture decision record.

Most rules are about a link between two actors: the main agent and a builder, an agent and a ticket. A rule like that has to sit where both ends can read it. In version 1 it did not, so each end's file got its own copy, and the copies drifted. About 20 rules were each written in 4 to 12 places.

So `AGENTS.md` is the centre. A skill keeps the steps of its own procedure, the manual for its own tool, and rules that are its own alone. It holds no copy of a core rule. Kasey is not a link of his own: each topic says where he comes in.

## 3. Part 1: the core

### The fixed sections of `AGENTS.md`

These stay as written in every repo, because shared pieces rely on them. This is a first cut, to be confirmed when the example is marked up (see part 3).

| Section | What it holds | What relies on it |
| --- | --- | --- |
| House rules | The rows on models for subagents, when reviews are asked for, fix rounds, no credit to an AI, other sessions, and how this file changes | `stream`, `review-code-change`, `handoff`, the builder |
| Skills | Which skill to load at which moment | Every skill: it is the one place that routes an agent to a skill |
| Subagents | Who is sent, what each works from, that none sends another or writes a context file | The builder and reviewer definitions, `review-code-change`, `verify-frontend-change` |
| Context files | The list of files, and "ask the human first" | Every subagent, because subagents do not get the domain document |
| Tickets | Who changes what on a ticket, and when | `linear`, `stream`, the builder, the reviewers, the verifier, the wrap-up, `handoff`, `to-issues` |
| Worktrees | Where building happens and how a branch is named | The three guard hooks, the builder, `stream` |
| Deciding what to build, and Building | The two routes, step by step | `grill-with-docs`, `to-prd`, `to-issues`, `review-code-change`, `verify-frontend-change`, `linear`, `stream` |

- Which other texts are fixed is not settled **(not yet confirmed)**. In version 1 Kasey ruled these fixed in every repo: every house rule, naming and layout among them; the opening paragraph of the Scheduled runs section; and the line under the stack table saying the table is the whole list. On 26 November he said the house rules "can have some changes and additions". Each is marked fixed or not, with him, when the example is marked up.
- A fixed section may hold a few slots for the repo's own values: its Linear team, its check command, where a ticket is proved. The example marks each slot.

Two pieces have agreed text that is not yet in any repo:

- **The tickets section.** The exact text is in `agents-tickets.md` in this folder.
- **The builder's lines on briefs and tickets.** The exact text is in `builder-ticket-lines.md` in this folder. They go in the builder definition.

Four lines of Org Assist's `AGENTS.md` change to match them (line numbers on 26 November):

- Lines 47 and 48, the builder's and the ticket reviewer's rows in the Subagents table. The handbook chapters come from the ticket, not from the brief.
- Line 52, which tells the sender to name the chapters in every brief. The tickets section replaces it.
- Line 54. Its sentences on a builder moving its tickets go, because the tickets section covers them. Its clause on an ADR change "carried in its brief" changes to "on its ticket or plan" **(not yet confirmed)**.

### What the tickets section settles

- **Who does what.** The main agent starts or cancels a ticket only on Kasey's say. Whoever builds moves it to In Progress. A decision, a change of scope or a blocker is recorded by whoever meets it, when it happens. A reviewer or a verifier changes nothing on a ticket.
- **Evidence.** The builder posts its own test evidence. The main agent posts the final proof.
- **What the statuses mean.**
  - In Progress: everything up to the merge, including local testing, the reviews and the pull request.
  - In Review: merged, and waiting to be proved in the most production-like environment the repo has.
  - Done: proved there.
- **What moves a ticket.** Linear moves it to In Review at the merge, by a team setting. The agent marks it Done after the proof. Later, a deploy pipeline can mark it Done.
- **A ticket with no pull request**, such as a spike, is Done when what it asked for is recorded on it. A stream's parent ticket follows the `stream` skill **(not yet confirmed)**.
- **The ticket is the specification.** The builder, and the reviewer who checks the work against the ticket, read its description, its comments and the handbook chapters on its `Standards:` line. The bug hunter reads only the code, and the verifier chooses its own chapters. A change of plan goes on the ticket, not into a brief.

### Briefs

- There is no general section on how to brief, and nothing about one-off subagents.
- A brief only points: which tickets, which worktree and branch, the order, where to stop, and what Kasey has authorised. It may also name handbook chapters.
- Each review skill goes on saying what its own brief carries: `review-code-change` for the two code reviews, `verify-frontend-change` for the verifier.

### Reviews

- Outside a stream, the main agent asks Kasey which reviews to send before sending any.
- In a stream, he is asked once, when the stream is planned, and the answer covers every lane. After that, reviews start without asking.
- Org Assist's `AGENTS.md` already says both, so nothing changes there. The `stream` skill keeps its own sentence that reviews start without asking.

### The domain document

- It is fixed whole.
- It is the home for the rules about who may write a context file, and for the formats of their entries. `AGENTS.md` keeps a short block of its own on this, for subagents, and `prototype` keeps a stricter rule of its own.
- Nothing in a context file changes without Kasey's yes to that specific change. The one exception is an ADR change whose exact wording is on a ticket or plan he approved.
- **The master copy** is the one in the setup skill's folder. A repo's copy is kept identical to it, and a change is made to both in the same piece of work **(not yet confirmed)**.

### What a repo sets for itself

- Its Linear team and ticket prefix.
- Its full local check, and what a new worktree needs before work starts.
- Its environments, and so what proves a ticket and what marks it Done. Some repos will have a production deploy that a person triggers by hand.
- Its stack, where its code goes, its tests and gates, and its scheduled runs.

## 4. Part 2: the shared pieces

### Skills

| Skill | What it is in version 2 |
| --- | --- |
| `linear` | The tool's manual. It no longer says who may change a ticket, and its meanings for In Progress, In Review and Done change to the ones above. It keeps Linear's own conventions: the labels and priority only a human sets, how a ticket an agent creates is labelled, projects. Its recipe for adding a label uses the tool's add and remove options |
| `stream` | Left as it is for now, with its sentence that reviews start without asking |
| `review-code-change` | Keeps what a code-review brief carries and what happens to a finding. The ticket reviewer takes its handbook chapters from the ticket. The method for breaking code in a throwaway copy leaves the coordinator's file and goes into the two files the reviewers read **(not yet confirmed)** |
| `verify-frontend-change` | Keeps what the verifier's brief carries. The verifier posts nothing on a ticket; it hands its evidence to the main agent |
| `session-wrap-up` | Proposes edits to other skills only when asked. Keeps its own procedure for decisions and pitfalls |
| `grill-with-docs` | Keeps its procedure. The shapes of a vocabulary entry and of an ADR file move into the domain document |
| `improve-codebase-architecture`, `prototype`, `to-issues`, `to-prd`, `handoff` | Each keeps its own procedure and loses its copies of core rules. `prototype` keeps its own stricter rule: it changes no document in the repo |
| `dev-standards-handbook`, `superpower-test-driven-development`, `superpower-verification-before-completion`, `diagnose`, `mailbox-agents` | Still relied on, and unchanged by this design. Trimming the two superpowers skills is an open leftover |
| `codex-dispatch` | Not part of this work. Another session has Codex |

Two skills tell an agent to add to a pull request that is already pushed: `handoff` and the wrap-up. A repo's rules may forbid that, so both defer to the repo **(not yet confirmed)**.

### Agent definitions

- **The builder.** Holds only what is special to a builder, and loses what `AGENTS.md` already gives it. It keeps its rules on when to stop, and on committing only with Kasey's authorisation. Its list of context files to read stays until subagents are given the context some other way **(not yet confirmed)**.
- **The code reviewer.** Short already. One of its lines partly repeats `AGENTS.md`; that part goes, and the rest of the line stays.

### The hooks the setup relies on

The hooks are part of the setup. They are why the text can be short.

| Hook | What it does | What the text no longer has to carry |
| --- | --- | --- |
| Orient gate | Before an agent reads code, brings a stale main folder up to date, and blocks a branch that is behind | "Pull before you look" |
| Write guard | Blocks edits and commits in the main folder of a repo that uses worktrees | Repeated warnings not to build on `main` |
| Worktree guard | Checks a new worktree is in the right folder, cut from the latest `main`, on a named branch | The worktree recipe in every skill and brief |
| Context hook | When a session starts, puts the domain document and the trimmed context files in front of the main agent | "Read these files first", for the main agent |

- The write guard acts only in a repo that has a `.claude/worktrees/` folder, and the context hook only in one that has `docs/agents/domain.md`. The other two act in any git repo.
- The guards' messages are to name a branch and a worktree folder the way `AGENTS.md` does. Today they use other words, and three of them cite rules that are not where they say.
- The context hook reads files written in the shapes the domain document gives. Two of those shapes are defined today only in the grill skill's files.
- The hook that injects the superpowers text at session start is not one the setup relies on. Whether it shrinks or goes is open.
- Do not multiply hooks.

### Linear settings

- For the repo's Linear team: a pull request opening sets In Progress, and a merge sets In Review. Nothing sets In Review before the merge.
- The agent changes these through Linear's API (application programming interface). Kasey does nothing by hand in the dashboard.
- **How it is today on the OrgAssist team.** Its rules are: a pull request opening sets In Progress, a review request sets In Review, and a merge sets nothing. On its last two finished tickets, every status change was made by an agent, including Done about 95 seconds after each merge. Linear moved nothing by itself.
- **What has been tried.** Reading a team's rules through the API works, and the calls to create, change and delete a rule exist. No write has been tried. Before relying on it, confirm that Linear's link to GitHub acts on that team at all.
- The setting changes at the same moment the new rule lands in `AGENTS.md`, because other sessions work on that team under the old rule **(not yet confirmed)**.

## 5. Part 3: the setup skill

**What went wrong in version 1.** Putting the reproducible parts in a template was fine. The trouble was the parts that have to flex: agents wrote long instructions for how to handle them, and the skill became too rigid to use.

**Version 2 is led by an example.**

- The skill holds one example `AGENTS.md`, taken from Org Assist's once the core has settled there. It tells the agent to talk the user through it.
- Each fixed section of the example carries one line naming what relies on it. That is how the agent knows what it must not break. Those lines are in the example only, not in a repo's own file.
- Everything unmarked is that repo's own choice. Kasey expects to copy Org Assist closely in a new repo. The freedom matters most when the setup goes into a repo that already exists.
- The skill lists what must exist at the end, and gives no steps for the conversation. The list includes the hooks above and what they need, the domain document, the context files, and the Linear team settings.
- The skill keeps the master copy of the domain document. The old template, the old example and their guides are thrown away. What happens to the skill's other files is decided when it is rewritten.
- This part is built last.

**Rulings from the first setup that the rewrite carries.** Kasey made these while version 1 was used on Org Assist. They live only in the old skill's files, so the rewrite must take them across by name:

- The skill may be run again on a repo. A second run finds what brought the user back, asks nothing already settled, and changes only that part.
- Never take a fact, a setting, wording or a choice from another repo unless Kasey says so.
- Never drop or loosen a rule the setup states without his yes.
- A setup ends with a ticket recording the sitting, then the first epics are agreed and the setup's own tickets filed under them.
- A setup ends with the repo's commit hook, CI and merge rules built and proved, before any product code.
- The rules that hold across the code get their own heading, "Rules across the code".

DEV-27 lists these and the smaller ones with them.

**Not yet decided:** a small script that checks, after a setup, that the fixed sections are intact and the hooks and settings are in place. Nor is it decided how a later change to a fixed section reaches a repo that is already set up.

## 6. How the work lands

### Where each piece lives

| Piece | Where | How a change lands |
| --- | --- | --- |
| Org Assist's `AGENTS.md` and domain document | The Org Assist repo | Kasey's yes to the exact text, then a pull request, as that repo's rules say |
| The skills | A git repo of their own, on Kasey's personal GitHub account | Edited in place. Committed and pushed only when Kasey says, with that account |
| The hooks | A git repo of their own, on the same account | The same. Its tests run first |
| The builder and reviewer definitions | A folder that is in no git repo | Edited in place, with a dated backup beside the file. Giving them a home with history is DEV-7 |
| Linear team settings | Linear | Through the API, by the agent |

The work is tracked in the Linear Dev team, under the SDLC project. Org Assist's own rule, that a change to agent tooling needs no ticket, is about its product tickets and does not change.

### The order

- **The core lands first.** A rule is added to `AGENTS.md`, and merged, before it is taken out of a shared piece. The skills are one folder used by every session, so an edit there takes effect at once.
- **The other sessions in the repo are told when it merges.** A session keeps the `AGENTS.md` it started with until it restarts or compacts.
- **Then the shared pieces**, the context files last. Within the context files, the formats move into the domain document before the grill skill is trimmed **(not yet confirmed)**.
- **The setup skill last**, once the core has settled.

## 7. Ruled out

Do not bring these back.

- A general list of everything that needs Kasey's yes.
- A section of `AGENTS.md` on what a brief holds.
- A line telling a builder what to do when a brief and a ticket disagree. A sample of every Org Assist session found no case.
- A rule for editing skills, in the `write-a-skill` skill.
- Changing the model of the wrap-up skill's transcript reader, the naming rule in Kasey's global instructions, or the model that does research on Codex.
- Recording any of this in Org Assist's own context files.
- A wrapper that passes the context files when a session is launched. Kasey's sessions run for weeks.

Kasey's global instructions are outside this work. Where they differ from a repo's `AGENTS.md`, treat `AGENTS.md` as right. That is guidance for whoever does this work; no file needs a line saying it.

## 8. Still open

Each of these stands alone and does not hold up the rest.

| Question | Where it is held |
| --- | --- |
| Do agents read the handbook chapters their work touches, and what about work with no ticket? | DEV-15 |
| Linear shows a new comment or status a minute or two late. How do agents cope? | DEV-17 |
| Subagents are to get the domain document and the trimmed context by a hook. Whether that works on Claude Code is untested | DEV-24 |
| Should the setup be packaged as a plugin? | DEV-14 |
| Does the builder's report have to say how each handbook chapter was used? | Here |
| Does the setup skill get the checking script? | Here |
| Does the superpowers hook shrink or go? | Here |
| The `stream` skill's small repeats | Here; to look at last |
| Links from one skill to another. A review counted 63, most of them not needed | Here |
| `AGENTS.md` repeats itself in three places, and copies the domain document's table of files | Here; for when the example is made |
| A decision made in a grill has no home until tickets exist | Here |
| Splitting `linear` into a short file and a reference file; the smaller trims; three stale lines in skills | Here |
| The handbook's router lets a sent agent send another when its brief allows. `AGENTS.md` says none does | Here |

Each change to Org Assist's `AGENTS.md` or domain document needs Kasey's yes to the exact text, and lands by pull request.

## 9. In this design but not yet confirmed by Kasey

These came from the evidence check, from the cold read, or were proposed to him. He has not said yes to each one.

1. The Linear team setting changes at the same moment as the rule in `AGENTS.md`, not before.
2. An ADR change's wording reaches a builder on the ticket or plan, not in the brief.
3. The formats move into the domain document before the grill skill is trimmed.
4. The builder's and the ticket reviewer's lists of context files to read stay until subagents are given the context.
5. `handoff` and the wrap-up defer to the repo on adding to a pushed pull request.
6. The throwaway-copy method goes into both files the reviewers read.
7. The revised rows of the tickets section: In Review set by Linear at the merge; a ticket with no pull request; what to do when Linear is slow.
8. The master copy of the domain document is the setup skill's.
9. Four defaults for the move of the formats:
   - drop the ADR "Status" line the grill skill adds, which the domain document forbids;
   - drop the vocabulary's "Flagged ambiguities" section, which the domain document does not allow;
   - leave the layout for a repo with several contexts as it is, since no repo in scope has several;
   - leave `prototype` keeping its notes in a file inside the prototype's own folder.

10. Which texts beyond the listed sections are fixed in every repo. See the note under the table of fixed sections: version 1's rulings and his remark of 26 November point different ways.
11. Whether four rules for changing a repo's checks become fixed text in every repo. They are: design first, then change one thing at a time; no check is switched off, loosened or moved without his explicit yes; the old check stays on until the new one passes; whoever pushes owns what breaks. Today they are only in the old setup skill, which a working agent never reads.

The ticket reviewer taking its handbook chapters from the ticket was ruled in outline on 26 November. Its exact lines are confirmed when they land.

## 10. What was measured

- **Who has `AGENTS.md`.** Every subagent in 77 Org Assist transcripts had it. None had the hook's text.
- **Briefs.** 1 of 15 builder briefs named a handbook chapter. 9 of 15 restated rules the builder already had.
- **Handbook chapters, tested 26 November.** Six Opus builders built one small ticket whose `Standards:` line named two chapters, under three wordings. All six read both chapters whole before writing code. Only the strict wording produced reports saying how each chapter was used.
- **Handbook chapters, in real builds.** Where a ticket carried a `Standards:` line (ORG-3 and ORG-4), the builders read every chapter on it whole, though no brief named any. The builders that read none had no ticket.
- **Linear's delay, 26 November.** A new comment was missing from six reads made 34 to 56 seconds after it was posted. A status change read as unchanged for between one and two minutes, and the tool's own reply showed the old status.
- **Linear on the OrgAssist team, 26 November.** See "Linear settings" above.
- **The evidence check, 25 November.** Three subagents checked 100 or so claims about where each rule is written. 91 held, and the rest were corrected.

## 11. For whoever does the work

- Launch no subagent without Kasey's explicit go.
- Explain a thing in plain words, with its background, before asking him to rule on it.
- Show him the exact words of any change to a context file, and wait for his yes.
- Leave Codex and the `codex-dispatch` skill to the session that has them.

## 12. Where the rest is

- The evidence, with file names and line numbers: `evidence.md` in this folder. It says where each rule is written today, and it is what the removal work is done from. Its line numbers were read on 25 November and will drift. It was written around five topics and an earlier numbering of "links", and it records two things this document has since corrected: what a merge does on the OrgAssist team, and that the chapters reach a builder through the brief. Where the two differ, this document is right.
- The review this started from: attached to DEV-11, which is closed.
- What a sweep of the four closed tickets found, and where each thing was put: DEV-29.
- The exact agreed texts: `agents-tickets.md` and `builder-ticket-lines.md` in this folder.
- This document replaces a requirements document written on 25 November, and a decisions file that was in this folder.
