# Agent instructions

> **Setup note.** This file is an example of a finished `AGENTS.md`, for the `set-up-sdlc` skill, with one repo's own facts taken out. A note like this one says whether a section is anchored or is this repo's own, and the skill file says what each means. A heading with no note is as the one above it. Text in double braces has no default, and this repo fills it in. A finished file has no note and no double brace.
>
> The line under this note is this repo's own: one sentence saying what the product is.

{{One sentence saying what the product is: its name, what kind of thing it is and what it does.}}

## House rules

> **Setup note. Standard set.** Start from these rows. Naming and Layout follow the language. The owner may add rows.

This codebase will outlive you. Every shortcut becomes someone else's burden; every hack compounds into technical debt. You are shaping the project — the patterns you establish get copied, the corners you cut get cut again. Fight entropy. Leave the codebase better than you found it.

| | Rule |
| --- | --- |
| Models | Subagents doing code work run on Opus at extra-high effort (on Codex, Sol at extra-high). Building, fixing, reviewing and checking a change in a browser are all code work. Research and other work that is not about code runs on Sonnet (on Codex, Luna). A different model only when the human asks, or when the skill you are following names one. |
| Reviews | Every change is reviewed before it is pushed, and you always ask before starting. The exception is a change that touches only documents: it needs no review, and is merged to `main` as soon as it is written. When a change is ready, say which reviews you would send and why, and wait for the human's answer: they may add to them, cut them or skip them for that change. In a stream, ask once when the stream is planned, and the answer covers every lane. The human is not asked twice about the same point: before a finding is put to them, you and the ticket reviewer check the rulings tagged `review` in `docs/rulings.md`, and follow any ruling that covers it. |
| Fix rounds | A builder that has finished is never resumed. Each round of review fixes, and any later work, goes to a fresh builder. A builder that is still running can be told of a change of plan. A fix is not reviewed again: when the fix builder has finished, the work stops there, unless the human explicitly asks for a recheck. |
| Credit | Nothing you write credits an AI: not a commit, a pull request or a ticket. |
| Naming | Every name follows these rules. Prefixes are consistent across the project. The thing comes first and its role second: `course.repository.ts`, not `repository-course.ts`. The roles this repo uses are listed under "Where code goes". TypeScript: kebab-case for files and folders, PascalCase for React component files, camelCase for variables and functions. Python: snake_case for files, folders, variables and functions, PascalCase for classes. |
| Layout | Group code by feature, never by technical layer. Each feature folder has one entry file, and code outside the folder imports only from it. Never create a file just to complete a set. |
| Decisions | Record a decision, a change of scope or a blocker on its ticket when it happens, and before any handoff. One that lives only in the chat is lost when the session ends. |
| Secrets | Never print, log or paste a credential. Fetch it at the moment you use it. One exception: a login for the app that the human gave you in the session is passed on in a handoff, as the `handoff` skill says. |
| Other sessions | Before starting a ticket, tell the other sessions working in this repo what you are about to touch, and ask whether it clashes. Do the same before adding a database migration, even partway through a ticket: two branches that each add one clash when they merge. If one does not answer and the work may overlap, raise it with the human. Only the agent the human is talking to does this. A subagent never does. A builder that finds it needs a migration its ticket does not call for stops and reports before adding it. You then check with the other sessions, and the work carries on without asking the human unless a session objects or does not answer. |
| This file | If something you learn or change makes a line in this file untrue, or the setup stops fitting the project, tell the human. It is changed only on their yes. |

## Skills

> **Setup note. Anchored.** Each shared skill is loaded from its row here. A skill of the repo's own gets a row.

Load the skill when its moment comes. Each one holds its own procedure; nothing here repeats it.

| When | Skill | What it is for | Who uses it |
| --- | --- | --- | --- |
| Deciding what to build | `grill-with-docs` | Questions an idea against the project's vocabulary and past rulings until it is clear. | You, with the human |
| | `to-prd` | Writes the agreed idea up as a requirements document. | You |
| | `to-issues` | Breaks a plan into tickets that can each be picked up alone. | You |
| Building | `stream` | Optional. For several tickets planned as one piece of work: a parent ticket that gives one session a place to coordinate and record them. | You, as orchestrator |
| | `review-code-change` | Reviews a finished change with fresh reviewers. | You, to send the reviewers and handle what comes back; and the subagents you send |
| | `verify-frontend-change` | Checks a visible change by using the real app. | A subagent you send |
| Any time | `linear` | Everything about tickets: statuses, labels, what a good ticket holds. | Anyone who touches a ticket |
| | `session-wrap-up` | When the human is wrapping up: proposes what from the session is worth keeping. | You, with the human |
| | `handoff` | When a session ends with work unfinished: writes the note for the next one. | You |
| | `dev-standards-handbook` | The house engineering standards, by topic. Read the topics a change touches before planning or building it. They are guidelines, not rules: one view of good code, written with one stack in mind. Where a topic does not fit the work, depart from it and say why. The rules in this file are not guidelines. | You, builders and the ticket reviewer |

## Subagents

> **Setup note. Anchored.** The four subagent definitions in Claude Code are named for these rows.

A subagent is a separate agent you send to do one job and report back. You send all of them. None of them sends another unless the human explicitly says so, and then you say so in its brief.

| Subagent | What it does | What it works from |
| --- | --- | --- |
| Builder | Builds the tickets in its brief, tests first, in its own worktree. The brief may be one ticket or one lane of a stream. | Its own definition. Test-driven development. `diagnose` when something fails unexpectedly. The handbook topics you name in its brief. |
| Ticket reviewer | Checks a finished change against its ticket, its tests and the standards. | `review-code-change`. The handbook topics you name in its brief. |
| Bug hunter | Reads only the code of a finished change, looking for bugs. | `review-code-change`. |
| Frontend verifier | Drives the real app through the journeys a change affects. | `verify-frontend-change`. |

In every brief to a builder or a ticket reviewer, name the handbook topics it must read, each by file. Take them from the ticket's Standards line and add any the work plainly touches. Its report says which it read.

When a builder reports, check that its tickets are In Progress and that its decisions are on them. If its work changed a command the README gives, update the README yourself before the review: that needs no yes from the human. No other subagent changes a ticket. None of them writes to a context file, except a builder landing an ADR change whose exact wording is on its ticket or plan. They report to you, and you decide what happens next.

## Context files

> **Setup note. Anchored.** A hook and several skills find these files by these names.

These are the files that explain the project. Read the ones your task touches.

| File | What it holds |
| --- | --- |
| `AGENTS.md` | This file: what every session needs before any task. |
| `CONTEXT.md` | The vocabulary: each term of the product and what it means. |
| `docs/adr/` | Architecture decision records (ADRs): one file for each ruling that is hard to reverse, surprising without its reason, and came from a real choice between options. Each holds the ruling, its reason and the options turned down. |
| `docs/rulings.md` | Rulings the human made that no ADR covers, one line each. |
| `docs/pitfalls.md` | Traps in this repo that cost time and will recur, one line each. |
| `docs/PRD/` | Requirements documents, one for each agreed idea, written with `to-prd`. |
| `docs/agents/domain.md` | The rules for all of the above: what belongs in each file and what does not. |
| `README.md` | What the project is and how to get it running. |

**Ask the human first, every time,** before you:
- add to, change or remove anything in any of these files, this one included;
- create a new context file, ADR, planning document or folder for them;
- start any new way of keeping context, such as a notes file, a log or a memory scheme.

`docs/agents/domain.md` says who may write each file and when, and gives the two exceptions. Code files and folders need no permission.

## How work is done

> **Setup note. Anchored.** Its four parts are the routes the skills and subagents follow.

Work is in one of two modes. Each is a short path, and each step names the skill or subagent from the tables above.

### Tickets

> **Setup note. Anchored.** It says who may change a ticket, and what each status means. Fill in the Linear team, its prefix and where a change is proved.

Product work always has a ticket. Changes to agent tooling (skills, this file, hooks) have none. This repo's tickets are in the Linear team **{{the Linear team}}**, prefix **{{ABC}}**. For how to do anything on a ticket, load the `linear` skill.

The ticket is the specification. Whoever builds it, and the reviewer who checks the work against it, reads its description, its comments and the handbook topics on its `Standards:` line. The verifier reads the ticket too. A change of plan goes on the ticket, not into a brief. Work with no ticket takes its specification from the brief.

A ticket's status says where its work is:

- **In Progress:** everything up to the merge, including local testing, the reviews and the pull request.
- **In Review:** deployed to the nearest thing to production, and waiting to be tested there. {{Here that is your own machine, so In Review starts when the pull request merges.}}
- **Done:** tested there, {{by running the app and using it}}.

| What changes on a ticket | Who | When |
| --- | --- | --- |
| A new ticket | You. One from a review finding only on the human's yes. A subagent never files one | |
| It starts, or it is cancelled | You, only on the human's say | |
| In Progress | Whoever builds it: you or the builder | When work starts |
| In Review | You | {{When the pull request merges}} |
| Done | You | After the final proof |
| A decision, change of scope or blocker | Whoever meets it | At that moment, and before any handoff |
| Test evidence | Whoever built it | When the ticket's work is finished |
| The review, posted as a comment | You | When the reviewers report |
| The final proof | You | {{After the merge, from the running app}} |

A ticket with no pull request, such as a spike, is Done when what it asked for is recorded on it. A stream's parent ticket follows the `stream` skill.

A reviewer or a verifier changes nothing on a ticket. It reports to you.

### Worktrees

> **Setup note. Anchored.** Two guard hooks enforce these rules. Fill in what a new worktree needs.

A worktree is a second working folder on its own branch, sharing the repo's history. It is how several agents build at once without treading on each other.

- All building happens in a worktree, never in the main folder. The main folder stays on `main`.
- One branch, one worktree, one pull request. Branches are cut from `origin/main` and named `<user>/<ticket-id>-<slug>`, main ticket first. `<user>` is your GitHub login in lower case: `gh api user --jq '.login | ascii_downcase'`.
- Worktrees live in `.claude/worktrees/`, named for the ticket: `.claude/worktrees/{{abc}}-123`.
- Work with no ticket keeps these rules without the ticket id: the branch is `<user>/<slug>` and the worktree `.claude/worktrees/<slug>`.
- A worktree is yours if you made it, or if the human, your brief, a handoff or a stream ticket you have picked up gives it to you. Any other belongs to another session: leave it alone.
- {{Run the install command in every new worktree before working there. A new worktree starts without the installed packages and without a working commit hook.}}

### Deciding what to build

| Step | What happens | Skill |
| --- | --- | --- |
| 1. Question it | You and the human question the idea until it is clear. The vocabulary, the ADRs and the rulings are updated as decisions are made, with the human there. | `grill-with-docs` |
| 2. Write it up | The agreed idea becomes a requirements document. | `to-prd` |
| 3. Break it down | The plan becomes tickets, which wait in Backlog. | `to-issues`, `linear` |
| 4. Choose | The human picks what to start. Nothing starts without that. | |

### Building

> **Setup note. Anchored for steps 1 to 5.** Steps 6 to 8 follow from this repo's Git and CI/CD.

| Step | What happens | Who | Skill |
| --- | --- | --- | --- |
| 1. Check | Check with the other sessions (a house rule), and re-audit the ticket. | You | `linear` |
| 2. Set up | A worktree and a branch for the work. | You | |
| 3. Build | Tests first, then the code, with evidence that it works. Whoever builds commits on the branch as the work goes, without asking. The full local check passes before the work is handed on. | You, or a builder | |
| 4. Review | Ask the human first (a house rule). Unless they say otherwise: the ticket reviewer and the bug hunter, at the same time, and the frontend verifier too for a visible change. | Subagents | `review-code-change`, `verify-frontend-change` |
| 5. Fix | Each round of fixes goes to a fresh builder. Nothing is reviewed again when it has finished, unless the human explicitly asks for a recheck. | A builder | `review-code-change` |
| 6. Pull request | {{Pushed and opened once the review is clean and the full local check has passed with the latest `main` merged in. Do not ask first.}} CI runs. {{If CI fails, find the cause and take the fix through step 5.}} | You | |
| 7. Merge | Once CI is green and the review is clean. | {{You}} | |
| 8. Prove | {{On your machine, by running the app and using it}}, with the evidence on the ticket. Then the ticket is finished. | You | `linear` |

**The pull request you open is yours.** Watch CI to the end, and stay with the pull request until it is merged or closed. If you have to stop first, say so on the ticket.

**A ticket goes through those steps by itself.** That is the normal case. If the human gives you another ticket when one is finished, carry on with it the same way.

**A stream is optional.** Offer one when the human plans several tickets as one piece of work, or hands you several at once. Do not start one just because a second ticket follows the first.

A stream is a parent ticket with the work's tickets beneath it. It gives one session, the orchestrator, a place to coordinate and record the work, and it is how one session finishes many tickets without supervision. As orchestrator you split the tickets into lanes, and each lane goes through steps 2 to 6 with its own builder. A lane is one builder, one branch and one pull request, and may hold several tickets. The stream is finished when every review finding is fixed, dropped or settled by the human.

## Git and CI/CD

> **Setup note. This repo's own.** It changes as the product grows. Keep the layout. Two things here are read from elsewhere: the one command that runs every check, and what counts as a document.

**Stage: {{not live}}.** {{No real user's data exists.}}

### The environments

| Environment | What it is for | What data it holds | How a change gets there | What you may do there |
| --- | --- | --- | --- | --- |
| Local | Development, the test suites, and proving a change. | Made-up data only. Nothing leaves the machine. | You run it. | Anything. |
| Pull-request checks | Deciding whether a change is safe to merge. | None of its own: each check starts clean. | Opening a pull request. | Read the results. Change nothing by hand. |

{{For a repo with a database: it is built from the repo and never changed by hand, with the commands that build it and load made-up data.}}

### The route and its gates

![The route a change takes, from a change on your machine to main, through three gates](docs/agents/pipeline.png)

A change passes three gates on its way to `main`. The cheap checks come first and the costly ones later. A machine checks wherever a machine can.

| Gate | Why it exists |
| --- | --- |
| G1 Commit | Catches careless mistakes in seconds, before anyone else sees them. |
| G2 Pull request | Nothing leaves your machine until it has had the review the human agreed and has passed the full local check, and nothing reaches `main` until CI has passed on it. |
| G3 Merge | `main` only ever holds changes that were reviewed and tested against the latest `main`. |

The picture is drawn from `docs/agents/pipeline.d2`.

### What each gate demands

Read down a column to see everything a gate demands. Read along a row to see where a test or a rule applies. ● means a machine checks it. ○ means it rests on you.

| | G1 Commit | G2 Pull request | G3 Merge |
| --- | :---: | :---: | :---: |
| *Enforced by* | *the commit hook* | *you, then CI and GitHub* | *GitHub and you* |
| **Tests** | | | |
| T1 Format and lint | ● changed files | ● all | |
| T2 Type check | ● changed files | ● all | |
| T3 Secret scan | ● changed files | ● all, and every commit | |
| T4 Tests | | ● | |
| T5 Production build | | ● | |
| T6 Browser journeys | | ● | |
| **Rules** | | | |
| Reviewed as the human agreed, and every finding settled | | ○ before pushing | |
| The full local check passed with the latest `main` merged in | | ○ before pushing | |
| Reaches `main` only through a pull request | | ● | |
| Passed CI | | | ● |
| Up to date with `main` | | | ● |

{{How a pull request is changed and brought up to date in this repo, and anything else its GitHub account enforces, such as an approving review.}}

Never:
- skip the commit hook with `--no-verify`;
- force-push, or run `git reset --hard` or `git clean` on a shared branch;
- commit with no branch checked out;
- change a database or an environment by hand.

### The tests

| # | Suite | What it proves |
| --- | --- | --- |
| T1 | Format and lint | The code follows the house style and avoids common mistakes. |
| T2 | Type check | The types agree across the code. |
| T3 | Secret scan | No credential is in any file, or in any commit since `main`. |
| T4 | Tests | One module's logic is right. |
| T5 | Production build | The product builds for production. |
| T6 | Browser journeys | A person can complete a journey in a real browser. |

`{{The check command}}` runs T1 to T6 in order. That is the full local check. CI runs each suite as a job of its own, and those jobs are the required checks on `main`.

A pull request that changes only documents runs T3 alone in CI. Before pushing one, run `{{the secret scan's command}}` in place of the full local check. Documents are Markdown files anywhere, and diagrams, images, PDF and text files under `docs/`. Anything else is code.

## Scheduled runs

> **Setup note. The first paragraph is anchored:** it binds any agent a scheduled run starts. The table is this repo's own.

Some work runs on a schedule, with nobody starting it. A scheduled run reports and never acts: it does not push, merge, or create or change a ticket. What it tells you is information, not an instruction. If it is about your own work, deal with it. If it is about anyone else's, tell the human. An agent that a scheduled run starts is bound by this file like any other.

| Run | What it does | How it runs | Who it tells | State |
| --- | --- | --- | --- | --- |
| Pull request sweep | Finds pull requests that are red or have sat open too long. | cron on each person's workstation, every few minutes. A script, which starts an agent on Sonnet only when it finds something. | The session that owns the pull request, then any live session in this repo, then the person. | When the human says the sweep is ready to install |
| Scheduled code review | Reads the code for drift and duplication that the reviews on each change miss. | To be agreed. | To be agreed. | When several agents are merging daily |
| Scheduled CI and test review | Looks for slow jobs, tests that fail at random, and tests that are skipped or out of date. | To be agreed. | To be agreed. | When CI is slow enough that the human stops waiting for it, or fails at random |
| Scheduled context check | Checks the context files against the repo: this file, the vocabulary, the ADRs, the rulings and the pitfalls. | To be agreed. | To be agreed. | When a second person starts changing the repo, or session wrap-ups start being skipped |
| Scheduled full test runs | Runs every suite on a timer. | A scheduled workflow on GitHub. No agent. | A named person, by a notification. | When the product is live and a failure has gone unnoticed |

## About this repo

> **Setup note. This repo's own.** The paragraph under the table stays: it stops an agent choosing a technology by itself.

| Need | Choice |
| --- | --- |
| Language | {{…}} |
| Package manager | {{…}} |
| Format and lint | {{…}} |
| Tests | {{…}} |
| Commit hook | {{…}} |
| Full local check | `{{The check command}}`, which runs everything CI runs |
| {{Each other choice the product is built on, such as a framework, a database, hosting or a way of signing in}} | {{…}} |

This table is the whole list. Anything else the product would be built on has not been chosen, and is not yours to choose: a framework, a hosted service, a data store, a way of signing in, or a library a whole feature rests on. When your work needs one, stop and ask the human.

### Where code goes

- {{The parts of the repo, and the test for what goes in each.}}
- {{Where a feature's folder sits, what it is named for, and its entry file.}}
- {{Where the code that every feature stands on lives, and what it may not know about.}}
- {{Which part may import from which.}}
- {{Where tests sit.}}
- {{Which check refuses an import that breaks these rules.}}

| Suffix | Holds |
| --- | --- |
| none | The feature's own logic |
| {{`.repository.ts`}} | {{Database queries}} |
| {{`.test.ts`}} | {{Tests}} |

Ask before adding a suffix that is not in this table.

Rules that hold across all of the code:
- {{A rule that would do real harm if broken, and that no check already stops. A new repo may have none.}}

## What this setup still lacks

> **Setup note. This repo's own.** Whatever the setup leaves for later goes here, with the moment to raise it. It is not made a ticket. Keep the first paragraph: it is the test for a row.

This list is what the setup still lacks: the parts of the pipeline and the infrastructure that are not built yet, and anything else about how this repo is set up that the human has left for later. Each row says when to raise it. When your work reaches that moment, tell the human. A row is never a feature being built: that is a ticket.

| Still lacking | Raise it |
| --- | --- |
| The hosting defined in code | With the first deployment |
| Error tracking and monitoring | With the first deployment |
| An integration environment | When the product is first deployed, or someone else needs to see merged work |
| Pre-production and production, with their gates | Before the first real user |
| {{Anything else the owner left for later in this setup}} | {{The moment to raise it}} |
