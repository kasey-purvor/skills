# Agent instructions

> **Setup note.** This file is the demo for the `set-up-sdlc` skill. It is Org Assist's `AGENTS.md` as it stood on 30 November 2026 (commit `64b0cdd`), with a note like this one under every heading. The notes are for whoever is setting up a repo. None of them goes into a repo's own file.
>
> Each note opens by saying how its section is treated:
>
> - **Keep as written.** Shared skills, agent definitions or hooks rely on this text, and the note names them. Copy it word for word. It changes only on the owner's yes, once they know what relies on it.
> - **Keep, with this repo's values.** The same, except for the values in double braces, such as `{{OrgAssist}}`. Those are Org Assist's. Put this repo's own in place of each, braces included.
> - **This repo's own.** The section shows what Org Assist agreed. Its content is this repo's, worked out with the owner, and its shape is a suggestion.
>
> A finished file has no note and no double brace left in it.
>
> The line under this note is this repo's own: one sentence saying what the product is, with its name, what kind of thing it is and what it does. Leave out what it is built with, what is built so far and what is planned. Those go out of date.

Org Assist is a web application that helps large organisations plan a reorganisation: modelling alternative structures as scenarios, seeing what each does to structure and cost, getting one approved, and tracking it through to completion.

## House rules

> **Setup note. This repo's own, starting from these rows.** A repo's house rules are its own. Offer the owner these rows as they stand. The owner keeps, changes or drops each one, and adds the repo's own. Something else leans on six of the rows. Before the owner changes or drops one of those, say what:
>
> - **Models:** `review-code-change` takes the model and effort for review work from it.
> - **Reviews:** `review-code-change` leaves it to this row to say when it is run, and `stream` assumes the human was asked once, when the stream was planned. Step 4 of Building points at it.
> - **Fix rounds:** no skill states it. Without the row, nothing says a finished builder is not resumed.
> - **Credit:** no skill and no agent definition states it.
> - **Other sessions:** `stream` points at it for who runs the check with other sessions. Step 1 of Building points at it.
> - **This file:** `session-wrap-up` works under it when it proposes a correction to this file.
>
> The Naming row gives the casing for TypeScript and Python, so a repo in another language adds its own. `handoff` relies on the exception in the Secrets row. The heading stays "House rules", because the Building table calls two of its steps "a house rule".

This codebase will outlive you. Every shortcut becomes someone else's burden; every hack compounds into technical debt. You are shaping the project — the patterns you establish get copied, the corners you cut get cut again. Fight entropy. Leave the codebase better than you found it.

| | Rule |
| --- | --- |
| Models | Subagents doing code work run on Opus at extra-high effort (on Codex, Sol at extra-high). Building, fixing, reviewing and checking a change in a browser are all code work. Research and other work that is not about code runs on Sonnet (on Codex, Luna). A different model only when the human asks, or when the skill you are following names one. |
| Reviews | Every change is reviewed before it is pushed, and you always ask before starting. The exception is a change that touches only documents: it needs no review, and is merged to `main` as soon as it is written. When a change is ready, say which reviews you would send and why, and wait for the human's answer: they may add to them, cut them or skip them for that change. In a stream, ask once when the stream is planned, and the answer covers every lane. The human is not asked twice about the same point: before a finding is put to them, you and the ticket reviewer check the rulings tagged `review` in `docs/rulings.md`, and follow any ruling that covers it. |
| Fix rounds | A builder that has finished is never resumed. Each round of review fixes, and any later work, goes to a fresh builder. A builder that is still running can be told of a change of plan. A reviewer is different: the same reviewer is resumed to check the fix. |
| Credit | Nothing you write credits an AI: not a commit, a pull request or a ticket. |
| Naming | Every name follows these rules. Prefixes are consistent across the project. The thing comes first and its role second: `course.repository.ts`, not `repository-course.ts`. The roles this repo uses are listed under "Where code goes". TypeScript: kebab-case for files and folders, PascalCase for React component files, camelCase for variables and functions. Python: snake_case for files, folders, variables and functions, PascalCase for classes. |
| Layout | Group code by feature, never by technical layer. Each feature folder has one entry file, and code outside the folder imports only from it. Never create a file just to complete a set. |
| Decisions | Record a decision, a change of scope or a blocker on its ticket when it happens, and before any handoff. One that lives only in the chat is lost when the session ends. |
| Secrets | Never print, log or paste a credential. Fetch it at the moment you use it. One exception: a login for the app that the human gave you in the session is passed on in a handoff, as the `handoff` skill says. |
| Other sessions | Before starting a ticket, tell the other sessions working in this repo what you are about to touch, and ask whether it clashes. Do the same before adding a database migration, even partway through a ticket: two branches that each add one clash when they merge. If one does not answer and the work may overlap, raise it with the human. Only the agent the human is talking to does this. A subagent never does. A builder that finds it needs a migration its ticket does not call for stops and reports before adding it. You then check with the other sessions, and the work carries on without asking the human unless a session objects or does not answer. |
| This file | If something you learn or change makes a line in this file untrue, or the setup stops fitting the project, tell the human. It is changed only on their yes. |

## Skills

> **Setup note. Keep as written.** This table is the one place that tells an agent which skill to load at which moment, so every shared skill relies on its row. A row goes only where the repo can never use the skill, and on the owner's yes: a repo with no screen to look at has no use for `verify-frontend-change`. A skill of the repo's own gets a row.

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

> **Setup note. Keep as written.** The builder's, the two reviewers' and the verifier's definitions, `review-code-change` and `verify-frontend-change` rely on it: it is where a subagent learns that none of them sends another unless the human says so, and what it may not change. If the Skills table loses `verify-frontend-change`, the frontend verifier's row goes from this table too.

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

> **Setup note. Keep as written.** The names and places are fixed. The context hook reads `docs/agents/domain.md`, `CONTEXT.md`, `docs/rulings.md`, `docs/pitfalls.md` and `docs/adr/` by those names, and `grill-with-docs`, `to-prd` and `session-wrap-up` write to them. The "ask the human first" block is here for the subagents that are given nothing else: only a builder, a ticket reviewer and a frontend verifier are given the domain document when they start.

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

> **Setup note. Keep as written.** The four parts under this heading are the routes the shared skills fit into. Each has a note of its own.

Work is in one of two modes. Each is a short path, and each step names the skill or subagent from the tables above.

### Tickets

> **Setup note. Keep, with this repo's values.** This is the only place that says who may change what on a ticket, and what In Progress, In Review and Done mean. `linear`, `to-issues`, `stream`, `handoff`, `session-wrap-up`, the builder, the reviewers and the verifier all rely on it. The repo's own values:
>
> - **The Linear team and its ticket prefix.** One repo has one team. The Linear tools cannot create a team: that takes an API key, or the owner does it in Linear. A new team needs the statuses the `linear` skill lists.
> - **The nearest thing to production.** It decides when In Review starts, how a change is tested before it is Done, and where the final proof comes from. For Org Assist it is the developer's own machine. A repo with a deployed environment names that one, and In Review starts when the change is deployed there. Some repos have a production deploy that a person starts by hand.

Product work always has a ticket. Changes to agent tooling (skills, this file, hooks) have none. This repo's tickets are in the Linear team **{{OrgAssist}}**, prefix **{{ORG}}**. For how to do anything on a ticket, load the `linear` skill.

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

> **Setup note. Keep, with this repo's values.** Two guard hooks hold these rules, and their messages use the same words. The worktree guard refuses a worktree outside `.claude/worktrees/`, one not cut from `origin/main`, and one with no named branch. The write guard refuses an edit or a commit in the main folder. The builder and `stream` rely on the rules too. The repo's own values:
>
> - **The ticket prefix** in the example folder name.
> - **What is run in a new worktree** before work starts there, and the sentence after it that says why: whatever gives it the same installed packages, commit hook and (in Python) virtual environment as the main folder. If nothing needs running, that bullet goes.

A worktree is a second working folder on its own branch, sharing the repo's history. It is how several agents build at once without treading on each other.

- All building happens in a worktree, never in the main folder. The main folder stays on `main`.
- One branch, one worktree, one pull request. Branches are cut from `origin/main` and named `<user>/<ticket-id>-<slug>`, main ticket first. `<user>` is your GitHub login in lower case: `gh api user --jq '.login | ascii_downcase'`.
- Worktrees live in `.claude/worktrees/`, named for the ticket: `.claude/worktrees/{{org}}-123`.
- Work with no ticket keeps these rules without the ticket id: the branch is `<user>/<slug>` and the worktree `.claude/worktrees/<slug>`.
- A worktree is yours if you made it, or if the human, your brief, a handoff or a stream ticket you have picked up gives it to you. Any other belongs to another session: leave it alone.
- Run `{{pnpm install}}` in every new worktree before working there. {{A new worktree starts without the installed packages and without a working commit hook.}}

### Deciding what to build

> **Setup note. Keep as written.** `grill-with-docs`, `to-prd` and `to-issues` each do one step of this route. Step 4 is what they lean on: the tickets wait in Backlog, and nothing starts until the human picks.

| Step | What happens | Skill |
| --- | --- | --- |
| 1. Question it | You and the human question the idea until it is clear. The vocabulary, the ADRs and the rulings are updated as decisions are made, with the human there. | `grill-with-docs` |
| 2. Write it up | The agreed idea becomes a requirements document. | `to-prd` |
| 3. Break it down | The plan becomes tickets, which wait in Backlog. | `to-issues`, `linear` |
| 4. Choose | The human picks what to start. Nothing starts without that. | |

### Building

> **Setup note. Keep, with this repo's values.** `review-code-change`, `verify-frontend-change`, `stream`, `linear` and the builder rely on this route. Steps 1 to 5 and the paragraphs under the table are the same in every repo, and one thing in them never moves: a change is reviewed, and its findings settled, before it is pushed. The stream paragraph names steps 2 to 6 by number, so the numbering stays. The repo's own values are in steps 6 to 8, worded from what it agrees under "Git and CI/CD":
>
> - **Step 6:** when a pull request is pushed and opened, and what happens when CI fails. Org Assist's wording comes from a rule of its GitHub organisation, that a branch can be pushed only once. Where a pushed branch can be updated, the fix goes through step 5 and is pushed to the same branch.
> - **Step 7:** who merges: the agent, or only a person.
> - **Step 8:** where a change is proved. It is the nearest thing to production named under Tickets.

| Step | What happens | Who | Skill |
| --- | --- | --- | --- |
| 1. Check | Check with the other sessions (a house rule), and re-audit the ticket. | You | `linear` |
| 2. Set up | A worktree and a branch for the work. | You | |
| 3. Build | Tests first, then the code, with evidence that it works. Whoever builds commits on the branch as the work goes, without asking. The full local check passes before the work is handed on. | You, or a builder | |
| 4. Review | Ask the human first (a house rule). Unless they say otherwise: the ticket reviewer and the bug hunter, at the same time, and the frontend verifier too for a visible change. | Subagents | `review-code-change`, `verify-frontend-change` |
| 5. Fix | Each round of fixes goes to a fresh builder, and the same reviewer checks the fix. | A builder | `review-code-change` |
| 6. Pull request | {{Pushed and opened once the review is clean and `pnpm check` has passed with the latest `main` merged in. Do not ask first. A branch can be pushed only once.}} CI runs. {{If CI fails, find the cause, close the pull request, and take the fix through step 5 on a new branch.}} | You | |
| 7. Merge | Once CI is green and the review is clean. | {{You}} | |
| 8. Prove | {{On your machine, by running the app and using it}}, with the evidence on the ticket. Then the ticket is finished. | You | `linear` |

**The pull request you open is yours.** Watch CI to the end, and stay with the pull request until it is merged or closed. If you have to stop first, say so on the ticket.

**A ticket goes through those steps by itself.** That is the normal case. If the human gives you another ticket when one is finished, carry on with it the same way.

**A stream is optional.** Offer one when the human plans several tickets as one piece of work, or hands you several at once. Do not start one just because a second ticket follows the first.

A stream is a parent ticket with the work's tickets beneath it. It gives one session, the orchestrator, a place to coordinate and record the work, and it is how one session finishes many tickets without supervision. As orchestrator you split the tickets into lanes, and each lane goes through steps 2 to 6 with its own builder. A lane is one builder, one branch and one pull request, and may hold several tickets. The stream is finished when every review finding is fixed, dropped or settled by the human.

## Git and CI/CD

> **Setup note. This repo's own.** Everything under this heading is what Org Assist agreed for a product that is not live and is deployed nowhere. Another repo's environments, gates, tests and rules are its own: a library has no environment beyond the developer's machine, and a live product has several. The headings and tables are a layout that has worked. The section describes only what exists, with one exception, "What this setup still lacks". Three things here are leaned on from the sections above:
>
> - the Reviews house rule lets a change that touches only documents go without a review, and this section says what counts as a document (here, under "The tests");
> - the Tickets section names the nearest thing to production, which is one of the environments here;
> - steps 6 to 8 of Building are worded from the rules here.
>
> The line under this note gives the product's stage: whether any real user's data exists yet.

**Stage: not live.** No real user's data exists.

### The environments

> **Setup note. This repo's own.** One row for each environment the repo has: what it is for, what data it holds, how a change gets there and what an agent may do there. Each environment answers one question, and two that answer the same question are one too many. The paragraph under the table is for a repo with a database: it is built from the repo and never changed by hand.

| Environment | What it is for | What data it holds | How a change gets there | What you may do there |
| --- | --- | --- | --- | --- |
| Local | Development, the test suites, and proving a change. | Made-up data only. Nothing leaves the machine. | You run it. | Anything. |
| Pull-request checks | Deciding whether a change is safe to merge. | Each check builds its own empty database. | Opening a pull request. | Read the results. Change nothing by hand. |

The database is built from the repo and never changed by hand. `pnpm dev:db` starts the developer's PostgreSQL, `pnpm build:db` builds it from the migrations, and `pnpm seed:db` loads made-up data. `pnpm dev` runs the first two, then starts the API and the web app. Every worktree shares one developer database, and the tests never use it.

### What this setup still lacks

> **Setup note. This repo's own.** This is the one place the file describes something that does not exist yet. Its first paragraph is the test for a row, and stays: a row is about how the code is checked, shipped, run or watched, and its trigger is a stage in the product's life. A feature fails that test, and so do a choice of technology and anything about one test. A row is deleted when the thing is built. If the setup lacks nothing, the heading goes.

This list is what the pipeline and the infrastructure still lack. A row is about how the code is checked, shipped, run or watched, and its trigger is a stage in the product's life, never a feature being built.

| Still lacking | Raise it |
| --- | --- |
| The AWS setup defined in code | With the first deployment |
| Error tracking and monitoring | With the first deployment |
| An integration environment | When the app is first deployed to AWS, or someone else needs to see merged work |
| Pre-production and production, with their gates | Before the first real user |

### The route and its gates

> **Setup note. This repo's own.** The picture and the table show Org Assist's three gates. A repo that deploys has more: one for each step that moves a change on. Number them G1, G2 and so on, in order, because "What each gate demands" uses the same numbers. The picture is drawn from a D2 file kept beside it, and is drawn again whenever the gates change. Org Assist's source is with this demo, as `pipeline-demo.d2`, to start from.

![The route a change takes, from a change on your machine to main, through three gates](docs/agents/pipeline.png)

A change passes three gates on its way to `main`. The cheap checks come first and the costly ones later. A machine checks wherever a machine can.

| Gate | Why it exists |
| --- | --- |
| G1 Commit | Catches careless mistakes in seconds, before anyone else sees them. |
| G2 Pull request | Nothing leaves your machine until it has had the review the human agreed and has passed the full local check, and nothing reaches `main` until CI has passed on it. |
| G3 Merge | `main` only ever holds changes that were reviewed, approved and tested against the latest `main`. You merge your own pull request once all of that is true. |

The picture is drawn from `docs/agents/pipeline.d2`.

### What each gate demands

> **Setup note. This repo's own.** One grid: the gates across the top, the tests and then the rules down the side. A filled dot means a machine checks it, and an open dot means it rests on a person. The two paragraphs under the grid come from rules of Org Assist's GitHub organisation: a pushed branch cannot be updated, and a pull request needs an approving review from a second account. A repo writes what its own account enforces. The "Never" list is the default one, and a repo adds to it.

Read down a column to see everything a gate demands. Read along a row to see where a test or a rule applies. ● means a machine checks it. ○ means it rests on you.

| | G1 Commit | G2 Pull request | G3 Merge |
| --- | :---: | :---: | :---: |
| *Enforced by* | *the commit hook* | *you, then CI and GitHub* | *GitHub and you* |
| **Tests** | | | |
| T1 Format, lint and boundaries | ● changed files | ● all | |
| T2 Type check | ● changed packages and those that depend on them | ● all | |
| T3 Secret scan | ● changed files | ● all, and every commit | |
| T4 Tests | | ● | |
| T5 Production build | | ● | |
| T6 Browser journeys | | ● | |
| **Rules** | | | |
| Reviewed as the human agreed, and every finding settled | | ○ before pushing | |
| `pnpm check` passed with the latest `main` merged in | | ○ before pushing | |
| Reaches `main` only through a pull request | | ● | |
| Passed CI | | | ● |
| Up to date with `main` | | | ● |
| One approving review, from an account other than the author's | | | ● |

A pushed branch cannot be updated: GitHub refuses any push to a branch that already exists. So a pull request that needs a change, or has fallen behind `main`, is closed and replaced by a new branch cut from `origin/main`. Cut the new branch in the same worktree, under the old name with a number added, such as `-2`. A replacement that only brings in `main` needs no new review. Keep a pull request open for as short a time as you can: push only when the work is finished and reviewed, and merge as soon as CI is green.

Every pull request you open is under the human's account, so the human cannot approve it. Give the approving review with the approver login your own instructions provide, then merge.

Never:
- skip the commit hook with `--no-verify`;
- force-push, or run `git reset --hard` or `git clean` on a shared branch;
- commit with no branch checked out;
- change a database or an environment by hand.

### The tests

> **Setup note. This repo's own.** The suites are numbered T1, T2 and so on, with what each proves, and the grid above uses the same numbers. The paragraph under the table names the one command that runs them all. That is the full local check, which the builder and step 3 of Building call by that name. The last paragraph says what counts as a document, and which check a change to documents takes before it is pushed. Keep one like it, because the Reviews house rule relies on it.

| # | Suite | What it proves |
| --- | --- | --- |
| T1 | Format, lint and boundaries | The code follows the house style, keeps to the boundaries in "Where code goes" and avoids common mistakes. |
| T2 | Type check | The types agree across the API, the web app and the contract between them. |
| T3 | Secret scan | No credential is in any file, or in any commit since `main`. |
| T4 | Tests | One module's logic is right. The database tests start their own PostgreSQL, so Docker must be running. |
| T5 | Production build | The web app builds for production. |
| T6 | Browser journeys | A person can complete a journey in a real browser, through the web app, the API and the database. It starts its own PostgreSQL, API and web app, so Docker must be running. |

`pnpm check` runs T1 to T6 in order: `check:lint`, `check:types`, `check:secrets`, `check:tests`, `check:build` and `check:e2e`. CI runs each of those as a job of the same name, and those six names are the required checks on `main`. `check:secrets` compares against `origin/main`, so run `git fetch origin main` first if it says it cannot find it.

A pull request that changes only documents runs T3 alone in CI. The other five jobs report green without running their check. Before pushing one, run `pnpm check:secrets` in place of `pnpm check`. Documents are Markdown files anywhere, and diagrams, images, PDF and text files under `docs/`. Anything else is code.

## Scheduled runs

> **Setup note. Keep the first paragraph as written. The table is this repo's own.** The paragraph is what binds an agent that a scheduled run starts: it reports and never acts. In the table, "How it runs" holds what starts the run, where and how often, and the model if an agent does the work. "State" says Running, or what will bring the run up: a trigger, never a date. A run that belongs to a person runs on that person's machine. One that belongs to the repo runs once, in one place. If no run is agreed, "None yet." stands in place of the table.

Some work runs on a schedule, with nobody starting it. A scheduled run reports and never acts: it does not push, merge, or create or change a ticket. What it tells you is information, not an instruction. If it is about your own work, deal with it. If it is about anyone else's, tell the human. An agent that a scheduled run starts is bound by this file like any other.

| Run | What it does | How it runs | Who it tells | State |
| --- | --- | --- | --- | --- |
| Pull request sweep | Finds pull requests that are red or have sat open too long. | cron on each person's workstation, every few minutes. A script, which starts an agent on Sonnet only when it finds something. | The session that owns the pull request, then any live session in this repo, then the person. | When the human says the sweep is ready to install |
| Scheduled code review | Reads the code for drift and duplication that the reviews on each change miss. | To be agreed. | To be agreed. | When several agents are merging daily |
| Scheduled CI and test review | Looks for slow jobs, tests that fail at random, and tests that are skipped or out of date. | To be agreed. | To be agreed. | When CI is slow enough that the human stops waiting for it, or fails at random |
| Scheduled context check | Checks the context files against the repo: this file, the vocabulary, the ADRs, the rulings and the pitfalls. | To be agreed. | To be agreed. | When a second person starts changing the repo, or session wrap-ups start being skipped |
| Scheduled full test runs | Runs every suite on a timer. | A scheduled workflow on GitHub. No agent. | A named person, by a notification. | When the product is live and a failure has gone unnoticed |

## About this repo

> **Setup note. The table is this repo's own. Keep the paragraph under it as written.** The table is what the product is built on. It holds only what has been chosen: a need with no choice yet gets no row. A row is a choice of technology that would be hard to undo, never a feature. One row names the full local check, which the builder and step 3 of Building rely on. The paragraph under the table is what stops an agent choosing a technology by itself, whether or not anyone listed the need.

| Need | Choice |
| --- | --- |
| Language | TypeScript |
| API | Fastify |
| Web | A React single-page application built with Vite. It has no server of its own. |
| Web components and styling | shadcn/ui and Tailwind CSS. Every visual value is a design token. |
| Database | PostgreSQL. Fields that differ from one customer to the next go in JSON columns. |
| Queries and migrations | Drizzle |
| Validation | Zod |
| Keeping customers' data apart | One set of tables shared by every customer, separated by row-level security |
| Hosting | AWS |
| Package manager | pnpm |
| Format, lint and boundaries | Biome, with dependency-cruiser for the import boundaries |
| Tests | Vitest. Testcontainers gives each run its own PostgreSQL. Playwright drives the browser tests. |
| Commit hook | Lefthook, with secretlint scanning for secrets |
| Full local check | `pnpm check`, which runs everything CI runs |

This table is the whole list. Anything else the product would be built on has not been chosen, and is not yours to choose: a framework, a hosted service, a data store, a way of signing in, or a library a whole feature rests on. When your work needs one, stop and ask the human.

### Where code goes

> **Setup note. This repo's own, under a heading that keeps its name.** The Naming house rule and the tests table point at "Where code goes" by name. The layout is written as rules, never as a map of folders: the parts of the repo and the test for what goes in each, then the rules inside a part. The table is the closed list of role suffixes for this stack, and the line under it stays. The last list holds the rules that hold across all of the code. A rule earns its place only if breaking it would do real harm and no check already stops it, and one whose reason is in an ADR names the ADR. A new repo may have none. The list may have a heading of its own, "Rules across the code".

- `apps/api` holds what needs the server or the database. `apps/web` holds what needs the browser. Code that needs none of them goes in `packages/`.
- `packages/contract` holds the Zod definitions of everything passed between the web app and the API. Any other package is created when its first code is written.
- A feature folder sits directly under `src/`. It takes its name from the term in `CONTEXT.md`, in kebab-case and singular, and has the same name in every part. Its entry file is `index.ts`.
- Code that every feature stands on lives in `src/platform/` in each app: the database connection, configuration, error types and logging. Nothing in it may know about a feature.
- Apps import from packages. Packages never import from apps. `apps/web` never imports from `apps/api`.
- Tests sit beside the file they test. Browser journeys are in `apps/web/e2e/`. Migrations are in `apps/api/migrations/`.
- The lint check (T1, `pnpm check:lint`) refuses an import that crosses these boundaries, or that it cannot resolve. Biome checks format and lint, then dependency-cruiser checks the boundaries.
- The web app's own roles are agreed when its first screen is built.

| Suffix | Holds |
| --- | --- |
| none | The feature's own logic |
| `.routes.ts` | The API's endpoints |
| `.table.ts` | Database tables |
| `.repository.ts` | Database queries |
| `.contract.ts` | Zod definitions, in `packages/contract` |
| `.test.ts` | Tests |
| `.e2e.ts` | Browser journeys |

Ask before adding a suffix that is not in this table.

Rules that hold across all of the code:
- Every table that holds a customer's data carries its customer and has a row-level security policy.
- Data passed between the web app and the API is defined once, with Zod, in `packages/contract`.
- The web app calls the API through one module.
- The session is a cookie the API issues. No token is kept in browser storage.
- The web app and the API are served under one domain.
