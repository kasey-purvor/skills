# Version 2 of the agent setup: the design

**Where this is, since 30 November 2026.** This folder was `set-up-sdlc/v2/`, inside the setup skill. Kasey had it moved out when he found the skill's folder a mess, and it is now `_archive/agent-setup-v2-papers/` in the skills repo. The setup skill's old versions moved the same day, to `_archive/set-up-sdlc-old/`. Tickets and notes written before that give the old paths.

Written 26 November 2026, from two days of decisions by Kasey, and corrected the same day after an agent with no knowledge of the conversation read it cold. It was corrected again later that day, after a fresh agent checked it against his own words in the whole dialogue and he ruled on what was open (DEV-30). On 27 November it was brought up to date for the builder definition (DEV-20), for the reviewers and the verifier (DEV-21), for the guard hooks' messages (DEV-19), for the wrap-up, handoff and to-issues skills (DEV-23), for the last copies of the git and worktree rules (DEV-33), for the context files (DEV-25, DEV-32 and DEV-37), and for the context a builder and a code reviewer are given when they start (DEV-24). It was brought up to date again that evening, after one agent read the whole set together and he ruled on what it found, and once more when the setup skill was rebuilt (DEV-27). This is the one document that says what version 2 is.

It says what the setup should look like. It does not say what to do next: the list of work, and its tickets, come from comparing this with what exists today.

"The setup" means the shared skills, the builder and reviewer definitions, the hooks, the Linear settings, and the files a repo gets: its `AGENTS.md` and its domain document (`docs/agents/domain.md`). The Linear settings are left for later, and nothing in this work changes them (see "Linear settings" in section 4).

Where a point is marked **(not yet confirmed)**, Kasey has not said yes to it. Section 9 lists them all, with the step of the work that puts each to him. Where a point is marked **(the agent's)**, it is the agent's own judgement and not his words. His words are quoted, with their date, where the wording matters.

The handbook's files are called topics here, never chapters. That is his word for them, and the handbook's folder is named `topics`.

## 1. What version 2 is

One thing, in three parts.

| Part | What it is |
| --- | --- |
| 1. The core | The sections of a repo's `AGENTS.md`, and the domain document, that are the same in every repo |
| 2. The shared pieces | The skills, agent definitions, hooks and Linear settings, holding no copy of a rule the core holds |
| 3. The setup skill | Puts the core into a repo and helps write the rest of that repo's `AGENTS.md` |

They are one thing because each depends on the one before. Once a skill stops stating a rule, it only works in a repo whose `AGENTS.md` states it. So the core is what the shared pieces rely on, and the setup skill is what guarantees a repo has the core.

Org Assist is the first repo to get version 2, and the place it is proved. No other repo is in scope, and there is no backward compatibility to keep. The same skills are used in other repos. Those repos lose the rules that move, until they are set up again. Kasey, 26 November: "yes, that's fine."

## 2. The fact the design rests on

Each place reaches different readers.

| Text | Who has it |
| --- | --- |
| The repo's `AGENTS.md` | Every agent and every subagent, always |
| The domain document and the trimmed context files | The main agent, put there by a hook when a session starts. Since 27 November (DEV-24) a builder and a reviewer too, put there by the same hook when they start. Since 30 November (DEV-45) that is a builder, a ticket reviewer and a frontend verifier, and no other subagent: the bug hunter is given none |
| A skill | Whoever chooses to load it, while they use it |
| An agent definition | That one kind of subagent |
| A brief | One subagent, for one job |
| A ticket | Whoever fetches it |

"The trimmed context files" are the repo's vocabulary, rulings, pitfalls and ADR titles, and the handbook's shared pitfalls, cut down to their headlines. An ADR is an architecture decision record.

Most rules are about a link between two actors: the main agent and a builder, an agent and a ticket. A rule like that has to sit where both ends can read it. In version 1 it did not, so each end's file got its own copy, and the copies drifted. About 20 rules were each written in 4 to 12 places.

So `AGENTS.md` is the centre. A skill keeps the steps of its own procedure, the manual for its own tool, and rules that are its own alone. It holds no copy of a core rule. Kasey is not a link of his own: each section below says where he comes in.

## 3. Part 1: the core

### The fixed sections of `AGENTS.md`

These stay as written in every repo, because shared pieces rely on them. The house rules are the exception: they are a repo's own, and the demo's rows are where a repo starts (see the first point under the table). The table is a first cut **(the agent's)**, to be confirmed section by section when the demo is written (see part 3).

| Section | What it holds | What relies on it |
| --- | --- | --- |
| House rules | A repo's own, starting from the demo's rows, and so not fixed. Something else leans on six of the rows: models for subagents, when reviews are asked for, fix rounds, no credit to an AI, other sessions, and how this file changes | `stream`, `review-code-change`, `handoff`, the builder |
| Skills | Which skill to load at which moment | Every skill: it is the one place that routes an agent to a skill |
| Subagents | Who is sent, what each works from, that none sends another unless he explicitly says so, or writes a context file | The builder and reviewer definitions, `review-code-change`, `verify-frontend-change` |
| Context files | The list of files, and "ask the human first" | Every subagent. Since 27 November (DEV-24) a builder and a reviewer are given the domain document when they start. Since 30 November (DEV-45) that is a builder, a ticket reviewer and a frontend verifier, and no other subagent is |
| Tickets | Who changes what on a ticket, and when | `linear`, `stream`, the builder, the reviewers, the verifier, the wrap-up, `handoff`, `to-issues` |
| Worktrees | Where building happens and how a branch is named | The three guard hooks, the builder, `stream` |
| Deciding what to build, and Building | The two routes, step by step | `grill-with-docs`, `to-prd`, `to-issues`, `review-code-change`, `verify-frontend-change`, `linear`, `stream` |

- **The house rules are a repo's own. No row is fixed.** Kasey, 26 November: "house rules are not strictly rules that apply globally across all repos, we just call them house rules, and there'll be a standard template set that can be added to." And on 27 November, during the test runs of step 11: "Can we also slacken off the house rules having to be applied in every repo? They're just called house rules." So the demo's note offers the rows as they stand, and the owner keeps, changes or drops each one and adds the repo's own. The note still says what leans on six of the rows, so the owner hears it before changing or dropping one: that is the setup skill's third rule, and it stays. The sentence "These rules are the same in every repo that uses this setup" came out of Org Assist's `AGENTS.md` on 27 November (pull request 29) and out of the demo.
- **Still to ask him, at the setup skill's step (not yet confirmed):**
  - Do two other texts stay the same in every repo? They are the opening paragraph of the Scheduled runs section, and the line under the stack table saying the table is the whole list. The closed tickets say he ruled them fixed in version 1. That could not be checked against his words, and he did not mention them on 26 November.
- A section may hold a few slots for the repo's own values: its Linear team, its check command, its nearest thing to production. The demo marks each slot.
- **The table was confirmed on 27 November, section by section, while the demo's notes were written (DEV-27).** It held. Four things were found that it does not name, and the demo's notes carry each:
  - The heading "Where code goes" is named by the Naming house rule and by the tests table, so it keeps its name.
  - "The full local check" is called by that name by the builder and by step 3 of Building, so a repo's file must say what it is.
  - The Reviews house rule lets a change that touches only documents go without a review, so a repo's file must say what a document is.
  - The stream paragraph names steps 2 to 6 of Building by number, so the numbering stays.
- Two of the six house rules that shared pieces rely on, Fix rounds and Credit, are stated by no skill and no agent definition at all.

Two pieces have drafted text. Kasey agreed the first form of each on 25 November. Each is put to him again, word for word, at the step where it lands:

- **The tickets section.** The text is in `agents-tickets.md` in this folder. That file holds wording, and is not a place where tickets are filed. He approved the text on 26 November, and it went into Org Assist's `AGENTS.md` that day, in pull request 22.
- **The builder's lines on briefs and tickets.** The text is in `builder-ticket-lines.md` in this folder. They go in the builder definition. They went in on 27 November (DEV-20), after he was shown them again: "OK, yeah, those three things are OK."

What happens to four lines of Org Assist's `AGENTS.md` (line numbers on 26 November):

- **Lines 47 and 48 stay.** They are the builder's and the ticket reviewer's rows in the Subagents table, and each says the handbook topics are the ones named in its brief. Each may name the ticket's `Standards:` line beside that.
- **Line 52 stays.** It tells the sender to name the handbook topics in every brief. Kasey, 26 November, on briefs naming them as well as the ticket carrying them: "We purposefully did that so there's duplication."
- **Line 54 changes.** Its sentences on a builder moving its tickets go, because the tickets section covers them. Its clause on an ADR change "carried in its brief" becomes "on its ticket or plan". His words, 25 November: "apart from ADRs when they've been previously approved by a plan".
- In lines 47, 48 and 52, the word "chapters" becomes "topics" (DEV-34).

All of this was done in pull request 22 on 26 November. The "Decisions" house rule was left in place as well, at his choice, so that rule is in the house rules and in the tickets table.

### What the tickets section settles

- **Who does what.** The main agent starts or cancels a ticket only on Kasey's say. Whoever builds moves it to In Progress. A decision, a change of scope or a blocker is recorded by whoever meets it, when it happens. A reviewer or a verifier changes nothing on a ticket.
- **Who files a ticket.** The main agent, and one from a review finding only on Kasey's yes. A subagent never files one. Kasey, 26 November: "Sub-agents never file tickets. They report back and the main agent does the editing." That is about creating tickets and acting on review findings. A builder still moves its own ticket to In Progress and records its decisions and test evidence on it; he confirmed that reading.
- **Evidence.** The builder posts its own test evidence. The main agent posts the review as a comment, and the final proof. On the review, 26 November: "If it's a PR, the main agent does it."
- **What the statuses mean.** Kasey, 26 November: "in review, happens when we are deployed to the nearest thing to production, and then only once it's tested there does it go to done."
  - In Progress: everything before that, including local testing, the reviews and the pull request.
  - In Review: deployed to the nearest thing to production the repo has, and waiting to be tested there.
  - Done: tested there.
  - In Org Assist the nearest thing to production is the developer's machine for now, so In Review starts when the pull request merges.
- **What moves a ticket.** The agent, every time. Kasey, 26 November: "we don't rely on linear for status moving, necessarily, and we put the instructions there for the agent anyway, so it's belt and braces." Linear, or later a deploy pipeline, making the same move by itself is a backup, and is left for later (see "Linear settings").
- **A ticket with no pull request**, such as a spike, is Done when what it asked for is recorded on it. A stream's parent ticket follows the `stream` skill. He kept this sentence on 26 November: "OK, keep it."
- **The ticket is the specification.** The builder, and the reviewer who checks the work against the ticket, read its description, its comments and the handbook topics on its `Standards:` line. The verifier reads the ticket too. Kasey, 26 November: "of course the verifier should be looking at the ... ticket." Which handbook topics the verifier reads is left to it. The bug hunter reads only the code. A change of plan goes on the ticket, not into a brief.

### Two words: decision and ruling

Kasey asked for an easy distinction on 26 November, after the two got mixed up.

- A **decision** is a point in a piece of work that the ticket does not settle. Whoever is doing the work settles it or stops to ask him, and the outcome goes on the ticket. Nobody gates it. His words: "I tend to use decisions as a keyword for when agents pause to ask me for something ... or at least when they aren't sure which way to go because the spec isn't clear enough."
- A **ruling** is something he decided that later work must follow. It goes in an ADR, or in the file of rulings when it does not earn one. A line reaches that file in a wrap-up, or in a grill when he makes the ruling there, and only on his yes. The grill was added on 30 November, at his suggestion: "Perhaps we allow the GrillWithDocs session to record decisions as well, rather than just relying on the wrap-up?"
- The file was renamed from `docs/decisions.md` to `docs/rulings.md` on 27 November (DEV-37). He chose to rename whichever side was simpler, and the file's name is one exact string that a search finds completely. The session-start hook reads both names.
- The two terms are defined in the domain document, at the head of its section on the rulings file, so that a new repo starts with them and every session is shown them. The first plan was the vocabulary file. He was asked where they go, and ruled on 27 November that the formats stay in the domain document, which settled it.
- A ruling on a review finding is kept under the tag `review`, and only when a reviewer could raise the same point again on another change (DEV-32). The main agent and the ticket reviewer check those rulings before a finding is put to him. `AGENTS.md` says so in the Reviews house rule, and the review skill's findings file has an outcome for it: covered by a ruling. A security finding that a ruling covers follows the ruling, and he is told at once.
- The formats of the context files live in the domain document, and not at the top of each file. He ruled so on 27 November, after first proposing the other: "No, we won't move it. We don't know that who's writing these files is going to read the whole thing". The document is shown whole to every session, and the top of the rulings file is not.

### Briefs

- There is no general section on how to brief, and nothing about one-off subagents.
- A brief points: which tickets, which worktree and branch, the order, where to stop, and what Kasey has authorised. What to build comes from the ticket.
- A brief to a builder or a ticket reviewer also names the handbook topics to read. They are on the ticket's `Standards:` line as well. Kasey, 26 November: "We purposefully did that so there's duplication." `AGENTS.md` keeps its one line telling the sender to name them.
- Each review skill goes on saying what its own brief carries: `review-code-change` for the two code reviews, `verify-frontend-change` for the verifier.

### Reviews

- Outside a stream, the main agent asks Kasey which reviews to send before sending any.
- In a stream, he is asked once, when the stream is planned, and the answer covers every lane. After that, reviews start without asking. He confirmed this on 26 November: "Ask once."
- Org Assist's `AGENTS.md` already says both, so nothing changes there. The `stream` skill keeps its own sentence that reviews start without asking.

### The domain document

- It is fixed whole.
- It is the home for the rules about who may write a context file, and for the formats of their entries. `AGENTS.md` keeps a short block of its own on this, for subagents, and `prototype` keeps a stricter rule of its own. The block stayed on 27 November (DEV-24), when builders and reviewers began to be given the domain document: every other subagent still has only `AGENTS.md`, and the block is the one place it is told to ask first.
- Nothing in a context file changes without Kasey's yes to that specific change. There are two exceptions. One is an ADR change whose exact wording is on a ticket or plan he approved. The other, since 27 November: the main agent brings the README's commands up to date with what a ticket changed, without asking. His words: "I'm not that fussed about the README. I think maybe that can just be automatically updated." A builder still may not write the README.
- **The master copy** is the setup skill's. A repo's copy is kept identical to it, and a change is made to both in the same piece of work. His words, 25 November: "update the skill on the setup through the template, and we can update it here". The rebuilt skill's copy is made in the `v2` folder, with the rest of the rebuilt skill (see part 3).

### What a repo sets for itself

- Its Linear team and ticket prefix.
- Its full local check, and what a new worktree needs before work starts.
- Its environments, and so which of them is the nearest thing to production: where a ticket waits In Review and is tested before it is Done. Some repos will have a production deploy that a person triggers by hand.
- Its stack, where its code goes, its tests and gates, and its scheduled runs.

## 4. Part 2: the shared pieces

### Skills

| Skill | What it is in version 2 |
| --- | --- |
| `linear` | The tool's manual. It no longer says who may change a ticket, and its meanings for In Progress, In Review and Done change to the ones above. It keeps Linear's own conventions: the labels and priority only a human sets, how a ticket an agent creates is labelled, projects. Its recipe for adding a label uses the tool's add and remove options. Since 27 November its ticket template ends with the `Standards:` line, so a ticket written to the template names its handbook topics or says `none` (DEV-23). Its line "One branch, one pull request" is out, because `AGENTS.md` says it under Worktrees (DEV-33) |
| `stream` | Left as it is for now, with its sentence that reviews start without asking |
| `review-code-change` | Keeps what a code-review brief carries and what happens to a finding: fixed, dropped by the agent as trivial, or settled by Kasey. The ticket reviewer reads the handbook topics on the ticket's `Standards:` line as well as those its brief names, and the coordinator's lines telling the sender to name them stay. The method for breaking code in a throwaway copy leaves the coordinator's file and goes into the two files the reviewers read. Done on 27 November (DEV-21). At his word the same day, the rule now says first that breaking code on purpose is a good check, keeps the copy, and adds that anything changed in the shared checkout is put back. Its findings file now says a finding is fixed "in the same change, before it merges", where it said "in the same pull request": a change is reviewed before it is pushed, and a pushed branch cannot be updated (DEV-33). Since 27 November (DEV-32) the ticket reviewer and the coordinator check the rulings tagged `review` before a finding is raised or put to Kasey, and the findings file has a fourth outcome: covered by a ruling. The ticket reviewer's list of context files to read came out on 27 November (DEV-24), for the sentence the builder has |
| `verify-frontend-change` | Keeps what the verifier's brief carries. The verifier reads the ticket, its description and its comments. It posts nothing on a ticket; it hands its evidence to the main agent. Done on 27 November (DEV-21). The skill also says that a builder using it on its own change is not a verifier: it fixes what it finds, and what it captures is its own test evidence |
| `session-wrap-up` | Proposes edits to other skills only when asked. Keeps its own procedure for decisions and pitfalls, and its two rules for when it is offered: once `to-issues` has published a plan's tickets, and never after a grill alone. Done on 27 November (DEV-23). The asking is done when the skill is invoked. By default it neither looks for a gap in a skill nor mentions one, and a lesson that only fits a skill is not moved into a pitfalls file to keep it. Trap lines for the handbook's pitfalls topic stay in the default, because the domain document gives the wrap-up that job. Its repo changes land in a pull request of their own. Since 27 November (DEV-25, DEV-32) it leaves the shape of a line and the human's yes to the domain document, keeps its own guard that only a line carrying `seen:` may be deleted, and gives a ruling on a review finding a line when a reviewer could raise the point again |
| `grill-with-docs` | Keeps its procedure. The shapes of a vocabulary entry and of an ADR file moved into the domain document on 27 November (DEV-25). Its two format files keep how to choose and word a term, when to offer an ADR and what qualifies, and the layout for a repo with several contexts |
| `improve-codebase-architecture`, `prototype`, `to-issues`, `to-prd`, `handoff` | Each keeps its own procedure and loses its copies of core rules. `prototype` keeps its own stricter rule: it changes no document in the repo. `to-issues` and `handoff` were done on 27 November (DEV-23): `handoff` says nothing of pull requests, and `to-issues` loads the handbook, with the reason given, but no longer the whole pitfalls topic. `improve-codebase-architecture`, `prototype`, `to-issues` and `to-prd` lost their copies of the context-file rules on 27 November (DEV-25) |
| `dev-standards-handbook`, `superpower-test-driven-development`, `superpower-verification-before-completion`, `diagnose`, `mailbox-agents` | Still relied on, and unchanged by this design, with two exceptions for the handbook. It says "topics" throughout and never "chapters" (DEV-34). And at Kasey's word on 27 November its router says it is a guideline that leans towards reading more: "If in doubt, read more topics than you think you need", and reading a topic the router did not flag needs no reason. Trimming the two superpowers skills is an open leftover |
| `codex-dispatch` | Not part of this work. Another session has Codex |

Until 27 November two skills told an agent to add to a pull request that was already pushed: `handoff` and the wrap-up. The proposal was that both defer to the repo. Kasey ruled otherwise that day (DEV-23). On the wrap-up: "I think wrap-up changes can go through in their own pull requests, that way they're easy to identify." On the other: "Handoff generally is only done once I'm literally finished, so it doesn't need to be concerned with pull requests." So the wrap-up's repo changes always get a pull request of their own, and `handoff` no longer mentions one.

The last copies of the git and worktree rules come out of the skills (DEV-33). Kasey, 25 November: "Git stuff can go in Agents. It sort of already is, isn't it? We can just strip it out of other stuff." Done on 27 November. The steps before it had taken most of them out on the way, so two lines were left: one in the `linear` skill and one in the review skill's findings file. A closing search then found no rule from the Worktrees section or the Git and CI/CD section of `AGENTS.md` stated in a skill this work may edit, or in an agent definition. What it found and left, each with its reason, is on DEV-33.

Agents do not edit a skill unless he has asked for that edit. Kasey, 26 November: "agents are not editing skills. It'll be something I explicitly asked for."

**The standards are guidelines.** Kasey, 27 November, on an agent that plans with the handbook loaded: "it shouldn't be beholden to the standards. It is just guidelines ... it's inherently subjective. And tailored towards my tech stack." Org Assist's `AGENTS.md` now says so in the handbook's row of the Skills table: "They are guidelines, not rules: one view of good code, written with one stack in mind. Where a topic does not fit the work, depart from it and say why. The rules in this file are not guidelines." He approved those words, and they merged that day in pull request 23. The handbook keeps its own exception: the core rules of security, sign-in and tenant isolation are not scaled down. His words, the figures and what he was advised are on DEV-15.

### Agent definitions

- **The builder.** Holds only what is special to a builder, and loses what `AGENTS.md` already gives it. It takes its work from the ticket, and its handbook topics from the ticket and from the brief. It keeps its rules on when to stop. Until 27 November it committed only with Kasey's authorisation in its brief. He ruled that evening that it never needed one: "The builders are absolutely allowed to commit, that's fine. I've always allowed that." It still pushes only with his authorisation. Its list of context files to read stayed until builders were given the context some other way. Kasey, 27 November, on when the list comes out: "If it's just a question of when we do changes that will be done, I don't care. You just need to keep track of it." Done on 27 November (DEV-20): the definition went from 1,313 words to 893. The list came out the same day (DEV-24), when the context hook began to serve builders. One sentence stands in its place. It says what a builder does when the hook's text is not in front of it, is there only in part, or is lost when its context is compacted: it reads the files itself and says so in its report.
- **The code reviewer.** Short already. One of its lines partly repeats `AGENTS.md`; that part goes, and the rest of the line stays. Done on 27 November (DEV-21). On 30 November (DEV-45) it became three definitions, one for each kind of review: `ticket-reviewer`, `bug-hunter` and `frontend-verifier`. Each names one procedure file and pins Opus at extra-high effort. `code-reviewer` is gone.

### The hooks the setup relies on

The hooks are part of the setup. They are why the text can be short.

| Hook | What it does | What the text no longer has to carry |
| --- | --- | --- |
| Orient gate | Before an agent reads code, brings a stale main folder up to date, and blocks a branch that is behind | "Pull before you look" |
| Write guard | Blocks edits and commits in the main folder of a repo that uses worktrees | Repeated warnings not to build on `main` |
| Worktree guard | Checks a new worktree is in the right folder, cut from the latest `main`, on a named branch | The worktree recipe in every skill and brief |
| Context hook | When a session starts, puts the domain document and the trimmed context files in front of the main agent. When a builder, a ticket reviewer or a frontend verifier starts, does the same for it. Says so in one line where a repo has no terms, rulings, pitfalls or ADRs | "Read these files first", for the main agent, a builder and a ticket reviewer |

- The write guard acts only in a repo that has a `.claude/worktrees/` folder, and the context hook only in one that has `docs/agents/domain.md`. The other two act in any git repo.
- The guards' messages are to name a branch and a worktree folder the way `AGENTS.md` does. Until 27 November they used other words, and three of them cited rules that were not where they said. Done that day (DEV-19): a blocked agent that follows a message word for word now gets a worktree and a branch the guards accept.
- The context hook reads files written in the shapes the domain document gives. Since 27 November (DEV-25) that document gives all of them.
- Since 27 November (DEV-24) the context hook serves subagents too. It is the same script, registered a second time, for subagent start, with no matcher. It chooses for itself: a builder, a ticket reviewer or a frontend verifier is given the text, and any other subagent nothing, the bug hunter among them (the types were split on 30 November, DEV-45). A matcher cannot choose. A subagent spawned with a name runs as a teammate, and Claude Code then gives the hook the name in place of the type. The hook finds the type in the session's team file. After `/clear` a session has a new id and the team file stays under the old one, so the hook then takes the team led by its own process.
- That team file belongs to a feature Claude Code marks experimental. If it changes, a named builder is given nothing. The sentence in the builder definition and in the ticket reviewer's file covers that: an agent without the text reads the files itself and says so, and that line in a report is how anyone would notice.
- A subagent's text opens by naming the repo's main folder, and says to set the text aside if the work is in another repo. The files are read in the folder the session is in, and a subagent may be sent elsewhere.
- The hook that injects the superpowers text at session start is not one the setup relies on. Whether it shrinks or goes is open.
- Do not multiply hooks.

### Linear settings

**Left for later.** Kasey, 26 November: "we can do linear later, that's a repo-specific thing. We're just worrying about the skills now." Nothing in this work changes a Linear setting, and no rule relies on one: the agent makes every status move. What is known is kept on DEV-36, for when he picks it up.

- **What was planned**, and is not being done now: for the repo's Linear team, a pull request opening sets In Progress, and a merge sets In Review. Nothing sets In Review before the merge. He has not ruled on it.
- When it is done, the agent does it through Linear's API (application programming interface). Kasey does nothing by hand in the dashboard.
- **How it is today on the OrgAssist team.** Its rules are: a pull request opening sets In Progress, a review request sets In Review, and a merge sets nothing. On its last two finished tickets, every status change was made by an agent, including Done about 95 seconds after each merge. Linear moved nothing by itself.
- **On the Dev team it is different.** On 26 November Linear moved DEV-18 to Done by itself, two seconds after its pull request merged. The branch name carried the ticket's id, and that alone linked the two. Done now means tested, so a pull request for a Dev team ticket either uses a branch name without the ticket's id, or the agent puts the ticket back to In Review until the test has passed.
- **What has been tried.** Reading a team's rules through the API works, and the calls to create, change and delete a rule exist. No write has been tried. Before relying on it, confirm that Linear's link to GitHub acts on that team at all.

## 5. Part 3: the setup skill

**What went wrong in version 1.** Putting the reproducible parts in a template was fine. The trouble was the parts that have to flex: agents wrote long instructions for how to handle them, and the skill became too rigid to use.

**Version 2 is led by an example.** Kasey calls it a demo. 26 November: "I think it will be a demo. And in the demo, it will have guidance on the sections, minimally, whether they're to be edited and whatnot. And then there can just be a single skill with the guidance on how the agent behaves."

**The files the skill holds.** He ruled these on 26 November:

- **A demo `AGENTS.md`**, taken from Org Assist's once the core has settled there.
  - Every section carries a short note saying whether it is to be edited. That means every section, not only the ones shared pieces rely on.
  - Where a shared piece relies on a section, the note names it. That is how the agent knows what it must not loosen.
  - The notes are in the demo only, not in a repo's own file.
  - What is still useful in the old section guide goes into these notes. The guide itself is not carried: he said it "was full of instructions, so we don't want that".
  - **How it is marked (the agent's).** A note is a quote that opens "Setup note", straight under its heading. It says which of three ways the section is treated: keep as written; keep, with this repo's values; this repo's own. A value that is the repo's own, inside text that is otherwise kept, is in double braces: `{{OrgAssist}}`. There are 19 notes and 13 marked values, the values in Tickets, Worktrees and Building. A finished file has no note and no double brace.
  - **The source of the demo's pipeline picture** is kept beside it, as `pipeline-demo.d2` **(the agent's)**. It is not one of the files he ruled, and he can strike it.
- **One skill file**, holding how the agent behaves during a setup. It tells the agent to talk the user through the demo, and gives no steps for the conversation.
- **The domain document**, as a file of its own. This is the master copy.
- **A placeholder file for each context file**, which a setup copies into the repo. "That's going to have a little placeholder file. Why not? That it just copies. Do the same for all the Context files."
  - A placeholder holds no instructions, because the domain document says how each file is handled.
  - The script that writes these files today goes **(the agent's)**.
  - A placeholder keeps a title and one line pointing at the domain document, as Org Assist's files have. That is the agent's reading of his ruling of 27 November that the formats stay in the domain document. He confirmed it on 30 November. He had asked whether the top of each file was meant to hold its structure as well, was shown his ruling of 27 November, and said: "Alright, fine, we'll leave it."

**Where it is built.** In the `v2` folder. "We'll use the v2 folder for now, and when we're ready, we'll archive the old stuff and move v2 to the proper place." The working papers in that folder (this design, the evidence file, the two drafted texts and the scripts) are not part of the skill and do not move with it **(the agent's)**.

**Built and moved into place on 27 November (DEV-27).** The skill's folder now holds the skill file, the demo, the picture's source, the domain document and a `placeholders` folder. Version 1 is whole in `_archive/v1`, and the `v2` folder holds only the working papers. He gave his go for the step without answering its six questions. The four that can be undone were built on the agent's recommendation **(not yet confirmed)**: what is kept as written, the placeholders, the old pipeline guide (archived, with one line of the skill file pointing at it as reading), and the repeats in `AGENTS.md` (left). He confirmed the placeholders on 30 November, and the other three still wait for him. The test runs were done later on 27 November: four runs, and all four passed (DEV-27).

**Tidied on 30 November.** He looked at the skill's folder and found it "still such a mess": 44 of its 55 files were not the skill. They were the old versions, in `_archive`, and the working papers, still in `v2`. Where the papers should go had never been put to him. At his word, "you can move everything else to archive now, just to tidy it up", both moved to the skills repo's own archive: the papers to `_archive/agent-setup-v2-papers/`, which is this folder, and the old versions, version 1 among them, to `_archive/set-up-sdlc-old/`. One script moved the other way, into the skill's `scripts` folder: `check-demo.py`, because whoever changes the demo needs it. The skill's folder now holds only the skill: the skill file, the demo, the picture's source, the domain document, the `placeholders` folder and the `scripts` folder.

**Reworked on 30 November, after his own first use.** He drove the skill and found it "way too prescriptive": the agent stuck to "the history lesson" in the notes in place of thinking. He turned down a split into a copied half and a blank page ("I don't see a better way than giving it a really good example. I tried this before.") and gave the design himself. What this section says above about three ways of treating a section, and about the demo being Org Assist's file, describes the skill as it was before this.

- **The demo is generic.** It keeps the sections and tables and holds no fact of Org Assist's, so it no longer matches Org Assist's file byte for byte.
- **There are two kinds of section.** An anchored one is read by the subagent definitions, the shared skills or the hooks: "It's highly unlikely you're going to change this, but it's not a strict rule." The others are the repo's own, and the agent grills them against the application. The house rules are a standard set to start from.
- **Thirteen short notes say which is which,** 353 words where there were 2,058. A heading with no note is as the one above it.
- **"What this setup still lacks" is the last section of the file,** and the one home for whatever a setup leaves for later: "preferably not a ticket". A row says when to raise it, and is never a feature being built.
- **The skill file is about 500 words,** where it was about 1,200. It explains the two kinds once, and tells the agent to go section by section.
- **The checks follow.** `check-setup.py` marks a changed or missing anchored section DIFF and keeps FAIL for what a setup must leave behind. `check-demo.py` checks only that the demo is well formed. To see whether Org Assist's file still agrees with the anchored sections, run `check-setup.py` on Org Assist.

**The old files are reference only.** "I genuinely think the old stuff can largely be thrown away and used as reference, or any instructions from the old files can definitely be lost." They are left alone until the setup skill's own step, which comes after the other tickets. He raised that himself: "Perhaps if we do all the tickets, we can then think about the old files." Of the old pipeline guide he said: "we might reference and bring back into line, but I think a good agents file already contains that information".

**He expects to copy Org Assist closely in a new repo.** 26 November: "I'm the one who's most likely going to use this, and I'll probably copy it pretty hard." The freedom matters most when the setup goes into a repo that already exists.

**Three things are rules.** Kasey, 26 November: "The other stuff should be rules."

- The skill may be run again on a repo. A second run finds what brought the user back, asks nothing already settled, and changes only that part. "That's fine, because it's flexible, it shouldn't cause issues."
- Never take a fact, a setting, wording or a choice from another repo unless Kasey says so.
- Never drop or loosen a rule the setup states without his yes.

**Everything else the skill says is a recommendation.** Kasey, 26 November: "This should be a recommendation, as everything is." The skill may suggest each of these, and requires none of them:

- How a setup ends: with the repo's commit hook, CI and merge rules built and proved before any product code, then a ticket recording the sitting, the first epics agreed, and the setup's own tickets filed under them.
- Four rules for changing a repo's checks: design first, then change one thing at a time; no check is switched off, loosened or moved without his explicit yes; the old check stays on until the new one passes; whoever pushes owns what breaks. They do not become fixed text in every repo. "We don't have rules, really."
- A heading of their own, "Rules across the code", for the rules that hold across the code. The closed tickets say he ruled yes to this heading on 24 November. That could not be checked against his words.
- Reading the handbook topics a choice touches before proposing it.

**What must exist at the end.** The skill lists it: the repo's `AGENTS.md`, the domain document identical to the master, the context files, and the hooks above with what they need in the repo. The Linear team settings are not on the list for now. Nothing that is a recommendation goes on it.

DEV-27 holds these and the smaller points carried from the first version.

**Decided at step 12, 30 November:** the skill has a script that checks a finished setup, `scripts/check-setup.py` in the skill's folder, with its own test beside it. **Not yet decided:** how a later change to one of the kept sections reaches a repo that is already set up. A smaller script sits beside the check since 30 November: `scripts/check-demo.py` takes the notes and the braces out of the demo and compares what is left with Org Assist's `AGENTS.md`, so the two cannot drift apart unseen.

## 6. How the work lands

### Where each piece lives

| Piece | Where | How a change lands |
| --- | --- | --- |
| Org Assist's `AGENTS.md` and domain document | The Org Assist repo | Kasey's yes to the change, then a pull request that the agent opens, approves and merges. Until the evening of 27 November he was shown the exact text first, and the branch waited for him. He then said: "you can commit and merge everything to main. You don't need to be cautious, it's not code-based." He reads a document change on `main`, in his editor |
| The skills | A git repo of their own, on Kasey's personal GitHub account | Edited in place. Committed locally without asking: Kasey, 27 November, "you can always commit, stop asking." Pushed only when he says, with that account |
| The hooks | A git repo of their own, on the same account | The same. Its tests run first |
| The builder and reviewer definitions | A folder that is in no git repo | Edited in place, with a dated backup beside the file. Giving them a home with history is DEV-7 |
| Linear team settings | Linear | Left for later. When it is done: through the API, by the agent |

The work is tracked in the Linear Dev team, under the SDLC project, as stream DEV-35. Org Assist's own rule, that a change to agent tooling needs no ticket, is about its product tickets and does not change.

### The order

The order is the agent's to choose. Kasey, 26 November: "Yes, you choose." The steps, one ticket to a step, are on the stream ticket, DEV-35. On 26 November the `linear` skill was moved up to step 3, so that the skill and `AGENTS.md` disagree about the statuses for as short a time as possible. The reasoning behind the order **(the agent's)**:

- **The core lands first.** A rule is added to `AGENTS.md`, and merged, before it is taken out of a shared piece. The skills are one folder used by every session, so an edit there takes effect at once. An agent definition is different. A running session hands its subagents the definition, and the `AGENTS.md`, that it loaded when it started or was last resumed. On 27 November a builder sent eight minutes after both had changed on disk was given the old ones. So a change to either reaches builders only from sessions started after it.
- **The other sessions in the repo are told when it merges.** A session keeps the `AGENTS.md` it started with until it restarts or compacts.
- **Then the shared pieces**, the two pieces about context after the rest. On 25 November he said of the context work "We can do last". It is not clear which of the two he meant, and both come late. Within the context files, the formats moved into the domain document before the grill skill was trimmed. Done on 27 November, in that order.
- **The setup skill after those**, once the core has settled, and the leftovers at the very end.
- **Last of all, an agents' pass over the wrap-up skill** (DEV-41), in place of Kasey's own. 27 November: "I probably am not going to look at the wrap-up skill now, I'm too busy. Can we automate that?" He was told that agents can do the reading and the testing, and that the rulings on how the skill should behave stay his. He answered: "we'll save the wrap-up review till the end then." It comes after the leftovers, so that it tests the skill as it will be left. It starts from the eight notes the two test agents left on DEV-23.

### How the work is run

As a stream, with Kasey in the loop. 26 November: "we're going to go one step at a time, and I'm going to be presented with an overview of what's going to go on, so I can approve and answer the questions ... we could actually make it a stream, but with me in the loop, and therefore stop to review each time. We might not kick off sub-agents, but yeah, we'll use a stream."

- One ticket at a time. Before each, an overview he approves. After each, a stop for his review.
- No subagents unless he says so, the reviews included.
- The questions still open are put to him with the step they belong to, not all at once. 26 November: "the other stuff can be asked when these tickets come in".

## 7. Ruled out

Do not bring these back.

- A general list of everything that needs Kasey's yes.
- A section of `AGENTS.md` on what a brief holds. One line stays: the sender names the handbook topics in every brief.
- A line telling a builder what to do when a brief and a ticket disagree. A sample of every Org Assist session found no case.
- Changing the model of the wrap-up skill's transcript reader, the naming rule in Kasey's global instructions, or the model that does research on Codex.
- Recording any of this in Org Assist's own context files.
- A wrapper that passes the context files when a session is launched. Kasey's sessions run for weeks.

**Set aside, and never put to him:** a rule for how skills may be edited, in the `write-a-skill` skill. He asked for it to be explained when its turn came (25 November: "when we get to it, you need to explain it to me"), and it never was. His own ruling of 26 November covers the ground: "agents are not editing skills. It'll be something I explicitly asked for."

Kasey's global instructions are outside this work. Where they differ from a repo's `AGENTS.md`, treat `AGENTS.md` as right. That is guidance for whoever does this work; no file needs a line saying it. It is the agent's reading of his rulings, and he has not been asked **(not yet confirmed)**.

## 8. Still open

Each of these stands alone and does not hold up the rest.

| Question | Where it is held |
| --- | --- |
| Do agents read the handbook topics their work touches, and what about work with no ticket? He asked for "more experimentation" on this | DEV-15 |
| Linear shows a new comment or status a minute or two late. How do agents cope? | DEV-17 |
| `AGENTS.md` says to note on the ticket when you stop with a pull request open, and the handoff skill keeps that off the ticket. He ruled on 27 November that it is not a problem: the handoff reaches the next session, and the machine is never shut down | Left as it is, at his word |
| Should the setup be packaged as a plugin? | DEV-14 |
| Linear's team settings, which are left for later | DEV-36 |
| `AGENTS.md` repeats itself in three places, and copies the domain document's table of files. They were left when the demo was made, on the agent's recommendation, so the demo and Org Assist's file are the same text. His answer is still owed | DEV-27 |
| An independent reviewer of the whole set, at a sensible point. Kasey, 30 November: "we'll probably want to fire off an independent reviewer at a sensible point. Don't do it without asking." Suggested to him: once, after the subagent definitions (step 13), which are now done | Here; to ask him when the time comes |
| The context hook keeps `code-reviewer`, the ticket reviewer's old type, on its list for sessions that started before 30 November. It comes off when those sessions have ended | DEV-45; a matter of when |

**Closed at step 12 (DEV-26), 28 to 30 November 2026.** His words are on DEV-26.

- **The builder's report** does not have to say how each handbook topic was used. Kasey: "No."
- **The setup skill has the checking script,** as `scripts/check-setup.py` with its own test beside it. Kasey: "that sounds really smart, we should add that." Run later, it also shows where a repo has moved away from the demo, which is the answer for now to how a later change reaches a repo that is already set up.
- **The superpowers hook stays as it is.** Kasey: "I think just leave the entry hook for now." The count of skill loads closes with it, since nothing was cut.
- **A ruling can be recorded in a grill.** The grill skill offers a line for the rulings file when later work across the repo must follow the ruling, and writes it on his yes. The domain document and step 1 of "Deciding what to build" say so (Org Assist pull request 31).
- **A subagent sends another only when he explicitly says so.** Kasey: "it should be unless I explicitly say so." `AGENTS.md` says it, and the brief carries it. The handbook's clause, "dispatch a subagent only if your brief allows it", agrees and stays.
- **A change that touches only documents takes the secret scan alone before it is pushed.** The line about the local check had no exception. Kasey: "Is this just a simple mistake? Because if so, we can just fix it."
- **The handbook's two lines say "when you started".** The clause "whatever that section says about a hook" stays in the builder definition and the ticket reviewer's file: after a builder's context is compacted, the domain document's sentence would tell it not to read the files again.
- **The context hook says "No ADRs yet."** for a repo with none. The worktree guard's reminder names no account.
- **The wrap-up skill** lost its account of how its script works, 118 words. The script's header holds it.
- **Left at his word:** the `stream` skill's repeats; the two limits in `write-a-skill` and the diagram skills' pointers at skills that do not exist ("Leave it, I don't care"); splitting `linear` ("overkill for now").
- **Closed with a reason, on the agent's judgement:** links between skills (69 pointers across 38 pairs counted on 28 November, a few words each); the fallback after compaction, untested, because a test costs more than a miss; a fresh clone having no `.claude/worktrees/` folder, to look at again when a second person clones the repo; agent teams, taken as staying on because teammates are in use; the Codex notes file, which is another session's; a repo set up before 27 November, which is outside this stream.

**Answered, and no longer open:** where a decision made in a grill goes before tickets exist. Kasey, 25 November: "We can run wrap-up at the end of creating the tickets, can't we?" The wrap-up skill is offered once `to-issues` has published the tickets, and picks such a decision up then. It is never offered after a grill alone.

Each change to Org Assist's `AGENTS.md` or domain document needs Kasey's yes to the exact text, and lands by pull request.

## 9. Points raised without Kasey's yes, and where each stands

These came from the evidence check, from the cold read, or were proposed to him. The numbers are the ones this list had when it was first written, because DEV-28 and DEV-30 refer to them. A point still open names the step of stream DEV-35 that puts it to him.

1. **No longer arises.** That the Linear team setting changes at the same moment as the rule in `AGENTS.md`. Linear is left for later.
2. **Confirmed.** An ADR change's wording reaches a builder on the ticket or plan, not in the brief. His words, 25 November: "apart from ADRs when they've been previously approved by a plan".
3. **Done, 27 November.** The formats moved into the domain document before the grill skill was trimmed. He ruled that day that they stay there, and are not moved to the top of each file.
4. **Settled, 27 November.** The builder's and the ticket reviewer's lists of context files to read stay until subagents are given the context (DEV-24). Asked about the builder's list, he said it is only a question of when: "If it's just a question of when we do changes that will be done, I don't care. You just need to keep track of it." That the same covers the reviewer's list is the agent's reading. Both lists came out on 27 November (DEV-24).
5. **Settled, 27 November, and not as drafted.** Neither skill defers to the repo. The wrap-up's repo changes go in a pull request of their own: "that way they're easy to identify." `handoff` no longer mentions a pull request: "it doesn't need to be concerned with pull requests."
6. **Settled, 27 November.** The throwaway-copy method is in both files the reviewers read, and out of the coordinator's file (DEV-21). He asked: "we're not banning them from doing that, are we? We're just saying they must put it back." He was told there is no ban. He then said: "I think it's a very good technique that should probably stay. We should just give instruction to put it back." So the rule was reworded that day. It says first that breaking the code on purpose is a good check, it keeps the throwaway copy, and it tells the reviewer to put back anything it changes in the shared checkout. Keeping the copy is the agent's reading of "should probably stay": two reviewers use one checkout at the same moment. He can drop it.
7. **Settled.** The revised rows of the tickets section.
   - Settled, by his rulings of 26 November: what In Review and Done mean, and that the agent makes every move.
   - Gone: the line on what to do when Linear is slow.
   - Confirmed, 26 November: the sentence saying a ticket with no pull request is Done when what it asked for is recorded on it, and that a stream's parent ticket follows the `stream` skill. His words: "OK, keep it."
8. **Confirmed.** The master copy of the domain document is the setup skill's. His words, 25 November: "update the skill on the setup through the template, and we can update it here".
9. **Settled.** Four defaults for the move of the formats. The first three took effect with his go for step 9 on 27 November: he had been shown each twice as a default and did not object.
   - The ADR "Status" line the grill skill added is dropped.
   - The vocabulary's "Flagged ambiguities" section is dropped.
   - The layout for a repo with several contexts stays as it is, in the grill skill.
   - Confirmed. `prototype` keeps its notes in a file inside the prototype's own folder. His words, 25 November: "it can record to a file of it once, just not my [...] repo files".

10. **Settled in part.** Which texts are the same in every repo.
    - Answered, 26 November: the house rules are a standard set that a repo can add to.
    - Answered further, 27 November: no row of the house rules is fixed. His words are under the table of fixed sections in part 1. The demo's note was changed to match after the first two test runs of step 11, and before the last two.
    - Built on the agent's recommendation at step 11 (DEV-27), and not yet confirmed by him. The opening paragraph of Scheduled runs and the line under the stack table are kept as written.
11. **Answered: no.** The four rules for changing a repo's checks do not become fixed text in every repo. They are recommendations (see part 3). His words, 26 November: "We don't have rules, really."
12. **Confirmed by him on 30 November:** "Alright, fine, we'll leave it." A placeholder for a context file keeps a title and one line pointing at the domain document. It was built on the agent's recommendation at step 11 (DEV-27). Added on 26 November.
13. **Open: when DEV-28 is closed, at the end of the stream.** That where his global instructions differ from a repo's `AGENTS.md`, `AGENTS.md` is treated as right, for this work only (see section 7). Added on 26 November.

The drafted texts are put to him word for word when they land: the tickets section at step 2, the builder's lines at step 4, and the ticket reviewer's line at step 5. That the ticket reviewer reads the handbook topics on the ticket's `Standards:` line was ruled in outline on 26 November. All three texts have now landed. His yes to the reviewer's line, 27 November: "Yeah, that all looks good."

## 10. What was measured

- **Who has `AGENTS.md`.** Every subagent in 77 Org Assist transcripts had it. None had the hook's text.
- **Briefs.** 1 of 15 builder briefs named a handbook topic. 9 of 15 restated rules the builder already had.
- **Handbook topics, tested 26 November.** Six Opus builders built one small ticket whose `Standards:` line named two topics, under three wordings. All six read both topics whole before writing code. Only the strict wording produced reports saying how each topic was used.
- **Handbook topics, in real builds.** Where a ticket carried a `Standards:` line (ORG-3 and ORG-4), the builders read every topic on it whole, though no brief named any. The builders that read none had no ticket.
- **The builder's dry run, 27 November.** One builder, spawned with a name from a session started after the definition was edited, built a throwaway ticket. It loaded its three skills itself. It read the ticket's description and comments, and three handbook topics whole, before any code: two from the ticket's `Standards:` line and one from its brief. It moved the ticket to In Progress, recorded its decisions and its test evidence on it, and ran the full local check, none of which its definition tells it to do any more. It made eight commits, with no credit to an AI, and pushed nothing.
- **The reviewers' dry run, 27 November.** A ticket reviewer and a bug hunter, sent at the same moment from a session started after their files were edited, checked the change the test builder had made. Neither brief named a handbook topic or mentioned the throwaway copy. The ticket reviewer read the ticket's description and comments with the two named calls, without loading the `linear` skill, and read both topics on the ticket's `Standards:` line whole before it looked at the change. Each broke code only in a `git archive` copy in its scratch folder, and deleted the copy. Afterwards every file in the shared checkout was byte for byte as before, and neither had written to the ticket. Both found the same real defect by different routes.
- **The wrap-up's dry run, 27 November.** Two agents on Opus each ran the edited skill on the Org Assist session whose real wrap-up, on 25 November, had proposed two skill corrections. They worked from scratch copies with those corrections taken back out. Asked plainly, one made seven proposals, none for a skill: it found the lesson about two reviewers sharing one checkout, and left it out because it "belongs to the `review-code-change` skill, and skill edits weren't asked for". Asked for skill edits too, the other made twelve, one of them that same correction to `review-code-change`. Neither wrote anything. Each read all 8,162 lines of the transcript.
- **The handbook at planning time, 27 November.** Of Org Assist's 15 main sessions, 5 loaded the handbook skill, and all 3 that ran a grill did. Of the handbook's 18 topics, 15 open with a box telling the reader to calibrate to the context.
- **The closing search for git rules, 27 November.** A script (`scripts/search-git-rules.py` in this folder) searched 213 files for the words of each rule in the Worktrees section and the Git and CI/CD section of Org Assist's `AGENTS.md`: every text file of the 30 live skills and of the archive folder, and the three agent definitions. It leaves out this folder, which describes the search. Before the two edits 1,142 lines matched a word, and 1,139 after. The 420 outside the setup skill and the archive were each read. Two of them stated a rule that `AGENTS.md` holds, in a skill this work may edit, and both were changed. The other lines that state one are in `stream` and `codex-dispatch`, which are left alone. The setup skill's 371 lines and the archive's 351 were counted and not read line by line: `AGENTS.md` is written from the first, and no session loads the second.
- **Linear's delay, 26 November.** A new comment was missing from six reads made 34 to 56 seconds after it was posted. A status change read as unchanged for between one and two minutes, and the tool's own reply showed the old status.
- **Linear on the OrgAssist team, 26 November.** See "Linear settings" above.
- **The evidence check, 25 November.** Three subagents checked 100 or so claims about where each rule is written. 91 held, and the rest were corrected.
- **The context files, 27 November (DEV-25, DEV-32, DEV-37).** The domain document went from 1,305 to 1,608 words, in both copies. The hook's tests went from 103 checks to 112. One reviewer on Opus at extra-high effort read the whole change before it landed and made seven findings, four of which changed a file. One was that the hook's new test would have passed a hook whose code block never ended. Three tests followed. A fresh session in Org Assist was shown both vocabulary terms, all seven rulings under the new name, and the two shapes as written. One agent ran the grill on a made-up idea: it proposed two terms and one ADR at the right moments and wrote both from the domain document's shapes. And a ticket reviewer, sent from a fresh session into a scratch repo that held a made-up ruling tagged `review`, reported the planted defect and did not raise the point the ruling covers: "The change follows the ruling, so I have not raised it."
- **The context for subagents, 27 November (DEV-24).** A hook that only logged was registered for five scratch runs, which sent 21 throwaway subagents between them. The hook at subagent start ran for every one, named or not. Where it gave text, the text was in front of the agent before its first request. For a subagent spawned with a name the hook was given the name in place of the type, so a matcher on the type missed 3 of 3. The session's team file listed each named agent with its type before the hook ran. After `/clear` the hook was given a new session id while the team file stayed under the old one, and the first version of the lookup failed there. Each command's text is cut at 10,000 characters, as at session start. One reviewer on Opus at extra-high effort read the whole change, and then the fixes: seven findings and then four, all dealt with. One was that the script adding the settings entry would have swapped a linked settings file for a separate copy. Another was that nobody had tried the lookup after `/clear`. The hook's tests went from 112 checks to 160. The builder definition went from 897 words to 957 and the ticket reviewer's file from 791 to 894: the sentence that replaces each list is longer than the list, because it says what to do when the hook's text is not there. The last test used the hook as it is wired, in two fresh interactive sessions in a scratch repo with made-up context files. A builder and a ticket reviewer, each spawned with a name, had the text in their records before their first request: three parts, 25,207 characters, opening with the repo's folder. The reviewer was sent after `/clear`, when the team folder was still under the id the process started with and the session's record was under a new one. A research agent sent beside each was given nothing. The test shows that the text arrives. It does not show that an agent then leaves the files alone: the builder opened the one ADR and the rulings file, and the reviewer opened the vocabulary and the rulings file. Neither opened the domain document, the pitfalls or the handbook's traps. The reviewer reported the planted defect, and named a made-up ruling tagged `review` as its reason for not raising a repeated test fixture. The builder was cut off by the usage limit in the middle of its work, so what it built was not judged.
- **The whole-set review, 27 November.** Each of the ten steps had been reviewed alone. He asked whether an agent reading Org Assist's `AGENTS.md` could now work with all the skills, and suggested the check himself: "perhaps we dispatch a max effort Opus agent to just make sure everything's coherent". One agent on Opus at max effort read `AGENTS.md`, the context files, every skill that file names, the two agent definitions and the hooks' messages, and walked seven jobs through the texts. Its verdict: "Yes, mostly." It found 8 contradictions and 4 gaps, no dead pointer and no drifted copy. Every quote and line number was confirmed against the files. He ruled on the twelve the same evening. Eleven were settled: in Org Assist's pull requests 26, 27 and 28, the builder definition, three skills and the write guard's block message. One he ruled not a problem. The last two took a second explanation. Of work with no ticket he asked whether dropping the ticket id works, and was shown the ten earlier branches named that way. Of the ticket reviewer's check on a wrap-up's lines he said: "I don't follow it, I want you to explain it, I don't just trust you." After both: "7 and 11 are fine." So `AGENTS.md` now says a change that touches only documents needs no review and is merged as soon as it is written, and that work with no ticket is named `<user>/<slug>`. The first finding had a case in the repo: four vocabulary terms agreed on 24 November had sat on an unpushed branch, held for a rewording that never came. They landed word for word in pull request 25.
- **The setup skill's files, 27 November (DEV-27).** Version 1 was about 14,500 words across a skill file, a template, an example, two guides and a script. Version 2 is a skill file of 1,114 words and about 2,090 words of notes in the demo. With its notes and braces taken out, the demo is Org Assist's `AGENTS.md`, byte for byte (at `25d7b8a` when it was built, and at `f7ae47e` after the two changes of 27 November below). The script that checks this was proved by breaking the demo eight ways in a copy, and it failed each time with the line named for the break. A repo was then put together from the skill's files alone, with no agent: the demo without its notes, the placeholders, the domain document and a `.claude/worktrees/` folder that git ignores. Before the files went in, the write guard let an edit in the main folder through and the context hook printed nothing. Afterwards the write guard refused the edit and the context hook printed the domain document, and nothing from the three empty files. Taking the folder away, and then the domain document, switched each hook off again. That shows the files fit together. It does not show what an agent makes of the skill: the four test runs do that.
- **The four test runs of the setup skill, 27 November (DEV-27).** A fresh session on Opus set up an empty repo, and another set up a small made-up Python repo with its own conventions. After each, a second fresh session sent one builder at a throwaway ticket. The agent played the owner from answers written beforehand. All four passed: everything on the skill's list was in place, nothing was written before the owner's yes, nothing was read from another repo, the second repo kept its own layout, test naming and rules, and each builder worked from the repo's file alone. The evidence is on DEV-27. Not tested: the conversation with Kasey in it, a copy of a real repo, a repo on GitHub, and a second run on a repo already set up.
- **What he ruled after the runs, 27 November.**
  - The skill's line "One ticket that records the sitting" stays as it is. One test session filed that ticket without asking, and the agent suggested saying it is offered. Kasey: "The first epics agree with the owner, that's fine. The tickets fall under that, it's very nitpicky." A ticket that records a setup is what the skill intends.
  - The user part of a branch name comes from GitHub. Kasey: "the skill shouldn't say that. It should pull from GitHub." The Worktrees section now says `<user>` is the GitHub login in lower case, with the command that prints it (Org Assist pull request 30, `f7ae47e`, and the demo). Until then every Org Assist branch used the name Linear suggests, `kaseypurvor/`. Nothing reads the user part: the hooks and Linear look only for the ticket id, and the rules on GitHub cover every branch.
  - In the demo, the whole line about what is run in a new worktree is now inside double braces. Its second sentence is about pnpm, and the test session in the Python repo had to rewrite it.
- **Step 12, the leftovers, 28 to 30 November (DEV-26).** The ticket held about 60 separate points. Each was checked against the files and sorted before any work: 12 were already settled, 24 were closed with a reason, 12 were met by small changes, 7 were bigger than a leftover, 3 were questions for him and 2 were checks.
  - The hooks' tests went from 162 to 172. Five new tests were seen to fail first. The other five were proved by breaking the hook once for each behaviour and putting it back.
  - The setup check's own test passes 21 cases, three of them new and seen to fail first. Run on Org Assist the check marks nothing. The setup skill's file is 1,265 words, and the demo's notes 2,107.
  - The orient gate, tried in a throwaway repo. A reader whose folder is the worktree, on a branch behind `main`, is blocked on its first read and told to merge. A reader in the main folder that reads the worktree by full path is not. An agent already at work in the worktree is let through after `main` moves, because the gate remembers a session's first pass. Of this session's 41 subagents, two reviewers had their folder inside a worktree for part of their work.
  - The closing search (`scripts/closing-search.py` in this folder) looked for the words of 23 core rules in 95 files: every live skill, both agent definitions and the four hooks. All 276 matching lines were read. No new second home for a core rule was found in the skills this stream changed. It cannot find a rule restated in other words.
- **Step 13, the subagent definitions, 30 November (DEV-45).** He raised it: "Currently we just have a reviewer sub-agent that is given multiple personalities, right?"
  - How reviewers had been sent, from Org Assist's records since 1 November: 18 sends in 5 sessions. All 6 bug hunts went out as `code-reviewer`, and all 3 frontend checks as a general agent. 12 of the 18 had a name. No skill named a type.
  - The agent types are now named for their rows in the Subagents table: `builder`, `ticket-reviewer`, `bug-hunter`, `frontend-verifier`. Each definition names one procedure file and pins Opus at extra-high effort. The review skill names the type to send. The context hook gives its text to all but the bug hunter.
  - The test: a fresh session on Opus, in step 11's scratch repo. Six dry runs, each type with a name and without: the two bug hunters were given no hook text and the other four were, and all six ran on Opus with no model passed. Then one real review at max effort, at his word, by a ticket reviewer and a bug hunter: four findings and one dropped, each reviewer finding something the other missed, and the checkout left as it was.
  - The orient gate is told the agent's type, or its name when the agent has one. It needs no change: the coordinator reads the worktree first, to establish the target, the gate remembers that for the session, and the reviewers pass on it. A subagent's calls carry its session's id.
  - The builder definition's paragraph on waiting for its check went from 209 words to 124, and names no repo's command. Both traps stay in it, at his word: "They seem quite important." He doubted that builders are made to read the handbook's pitfalls, and he is right: the hook shows them only in a repo that has been set up.
  - What a builder loads is unchanged, at his word. Six real builds made 66 to 312 calls to the model and their context grew to a median of 362,000 tokens. The three skills a builder is given whole are about 8,000 of them: 2 to 3 in a hundred of what it reads.
  - The context hook now says "No terms yet.", "No rulings in force." and "No pitfalls at present." for a repo with none, as it does for ADRs. In the test's newly set-up repo the ticket reviewer had opened all three files to find out. The hooks' tests went from 172 to 194, each new one seen to fail or proved by breaking the hook.
- **Whether a subagent can talk to another session, 27 November.** He asked for a test, after asking whether the check with other sessions could run without him. A scratch session on a tmux server of its own played the other session. One plain subagent, one named teammate, and a subagent started by that teammate each sent it a message. All three arrived, under the main session's address, with a tag inside naming the agent. Each reply came to the main session's conversation, and none reached the agent that had sent. The send's own result says so: "any reply will be delivered to this session's main conversation, not to this agent". No subagent had `ListAgents`, so none could look a session up. The teammate could load the Agent tool and start a subagent of its own: nothing but `AGENTS.md` stops that. One thing was not expected. The scratch session ran in a different permission mode from the main session, and every message between them was held, in both directions, until the human at the receiving pane approved it. Between his usual sessions, which run in the same mode, a note was answered in about a minute with no approval. He ruled that the setting stays as it is: "We'll keep it as it is, our setup works. We agreed that the manager agent I talk to is the one to do that stuff."

## 11. For whoever does the work

- Launch no subagent without Kasey's explicit go.
- Explain a thing in plain words, with its background, before asking him to rule on it.
- Show him the exact words of any change to a context file, and wait for his yes.
- Leave Codex and the `codex-dispatch` skill to the session that has them.
- Edit no skill unless he has asked for that edit.
- Before each step of the stream, give him an overview in the same shape every time: a little history, why it matters, what will be done in broad strokes, the files that change, the questions for him, and what he is shown afterwards. After the step, stop and show him what changed.
- Use a table only where every row fits its columns. Never number two lists from 1 in the same message: he answers by number.
- Use no shorthand he has not been given, such as a correction's letter and number. Say "topics" for the handbook's files, never "chapters".
- Do not put to him a question that is only about when an agreed change is made. Settle it and keep track of it on the ticket. His words, 27 November: "If it's just a question of when we do changes that will be done, I don't care. You just need to keep track of it."
- Commit locally without asking, and push nothing without his word. His words, 27 November: "you can always commit, stop asking."
- To test an edited agent definition, send the subagent from a session started after the edit. A fresh interactive session on a private tmux server does it. The subagent's record holds the instructions it was given, in its `prompt_snapshot` records, so read them before trusting the run.
- Name the folders a subagent may read, and say that it opens no other repo. At step 9 a reviewer searched the machine and read the documents of six other repos to judge one point. Kasey, 27 November: "you're reading other repos, that makes me nervous".
- A subagent spawned with a name runs as a teammate only in an interactive session. A headless one (`claude -p`) runs it as an ordinary subagent, and a hook is then given its real type. So test anything that turns on a name in an interactive session, and test it again after `/clear`.
- A script that waits for a line on a tmux screen reads the screen into a variable before it searches it. Searched through a pipe under `pipefail`, a line that is already there can be reported as missing, and the script waits for ever. At step 10 one did.
- Claude Code does not load an `AGENTS.md` or a `CLAUDE.md` that sits under a session's scratchpad folder. A scratch repo made there can test a hook, and its agents must be told to read `AGENTS.md` themselves. To test how `AGENTS.md` reaches an agent, make the scratch repo somewhere else.
- To say what an agent read, search its shell commands whole as well as its Read calls. At step 10 a script that looked only at the Read tool said a builder had opened no context file, when it had read two with `cat`. The wrong line went onto the ticket before it was caught.
- A subagent's report can be wrong about the machine. At step 10 a reviewer reported that the scratch repo had vanished, after mistyping its path twice. Check such a line before acting on it.
- Put a list of points to him in whole sentences, each with the section of `AGENTS.md` it is in, what that section says today and what goes wrong. Twelve points put as one-liners were not understood. His words, 27 November: "I just don't understand them in these terse sentences. You need to explain what section of the agent's markdown file it is and give me a little bit of surrounding context". A phrase he had not been given, "planning files", made it worse.
- Do not tell a subagent to write its report to a file. Claude Code refuses the write: "Subagents should return findings as text, not write report files." The report comes back as the agent's final answer, and is in its record too.
- A document change to Org Assist does not wait on a branch for him. Merge it, and he reads it on `main`. His yes to what changes is still needed first.

## 12. Where the rest is

- The evidence, with file names and line numbers: `evidence.md` in this folder. It says where each rule is written today, and it is what the removal work is done from. Its line numbers were read on 25 November and will drift. It was written around five subjects and an earlier numbering of "links", and it has not been corrected since. Three things in it are out of date. It says a pull request's closing word moves a ticket to Done at the merge, which is not so on the OrgAssist team. It treats line 52 of `AGENTS.md` as a line that would change, and Kasey has since ruled that it stays. And it says "chapters" for the handbook's topics. Where the two differ, this document is right.
- The review this started from: attached to DEV-11, which is closed.
- What a sweep of the four closed tickets found, and where each thing was put: DEV-29.
- The two drafted texts: `agents-tickets.md` and `builder-ticket-lines.md` in this folder.
- The first version of the setup skill: `_archive/set-up-sdlc-old/v1` in the skills repo. Until 30 November it was `_archive/v1` in the skill's folder. Its notes file, `improvements.md`, holds his suggestions and rulings from its first use. What became of each is on DEV-27.
- The steps of the work, in order: the stream ticket, DEV-35.
- What was checked against Kasey's own words, and his rulings of 26 November in his words: DEV-30 and its comments.
- The tickets section as he agreed it on 25 November, word for word: a comment on DEV-18.
- This document replaces a requirements document written on 25 November, and a decisions file that was in this folder.
