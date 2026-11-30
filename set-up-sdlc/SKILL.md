---
name: set-up-sdlc
description: Sets up a repo for this agent workflow with its owner. Writes the repo's agent instructions file (AGENTS.md) from a demo, copies in the domain document and creates the context files, so that the shared skills, the builder, the reviewers and the hooks work there. Use when setting up a new repo, bringing a repo that already has code into the workflow, or when a repo's setup has stopped fitting the project and is due another look.
disable-model-invocation: true
---

# Set up a repo

The shared skills, the builder and the reviewers hold no copy of the rules they work by. They rely on each repo's own `AGENTS.md` to state them. A setup gives a repo that file, the domain document and the context files, worked out with the repo's owner: the person you are setting it up with, who is "the human" in the repo's files.

## The files

| File | What it is |
| --- | --- |
| [AGENTS-demo.md](./AGENTS-demo.md) | The demo: one repo's finished `AGENTS.md`, with a note under every heading and that repo's own values marked |
| [domain.md](./domain.md) | The domain document: the rules for the context files. This is the master copy |
| [placeholders/](./placeholders/) | The context files a repo starts with, laid out as they sit in a repo |
| [pipeline-demo.d2](./pipeline-demo.d2) | The source of the demo's pipeline picture |
| [scripts/check-setup.py](./scripts/check-setup.py) | A check of a repo against the demo. It reports, and changes nothing |

## How to work

Read the demo with its notes, and the domain document. Look at the repo. Then talk the owner through the demo, and write the repo's own file from it.

- The demo's first note says how to read the rest. A section marked "keep" is copied, with this repo's values in place of the ones in double braces. Everything else is this repo's own choice: there the demo shows what one repo agreed, and nothing more.
- There are no steps for the conversation. How it goes depends on the repo and on its owner. A new repo may follow the demo closely. One that already has code keeps its own ways wherever they do not loosen a rule the demo states.
- What a setup writes are context files, so the domain document's rule holds from the first line: nothing goes into one until the owner has said yes to it.
- A setup writes only inside the repo. It changes no shared skill, no hook and nobody's global instructions.

## Three rules

1. **The skill may be run again on a repo.** A second run finds what brought the owner back, asks nothing the repo's files already answer, and changes only that part.
2. **Nothing comes from another repo unless the owner says so:** not a fact, a setting, wording or a choice. You may offer to look, and you look only on a yes. Say so in the brief of any subagent you send. The demo is one repo's file: its "keep" sections are there to be copied, and its other facts are an example, never an answer.
3. **No rule the setup states is dropped or loosened without the owner's yes.** A rule that is costly in this repo is still the owner's to give up. Tell them what relies on it, as the demo's note says, before they decide.

## What must exist at the end

- **`AGENTS.md`** at the repo's root, with every section the demo marks "keep", and no note or double brace left in it.
- **`docs/agents/domain.md`**, identical to [domain.md](./domain.md).
- **The context files:** `CONTEXT.md`, `docs/rulings.md`, `docs/pitfalls.md`, and the folders `docs/adr/` and `docs/PRD/`. Each is copied from [placeholders/](./placeholders/) where the repo has none. One the repo already has is left as it is.
- **A `.claude/worktrees/` folder**, kept out of git. The write guard acts only in a repo that has one.
- **The four hooks the setup relies on,** registered in Claude Code's settings on the machine: the orient gate (`orient-gate.sh`), the write guard (`write-guard.sh`), the worktree guard (`worktree-guard.sh`) and the context hook (`context-inject.py`). They belong to the machine and not to the repo. If one is missing, tell the owner: a setup does not install it.

## Recommendations

Everything below is a suggestion. Offer what fits the repo, and leave the rest.

**The conversation**

- Look before you ask. If the repo can answer a question, read the repo.
- Propose, do not interview: draft the thing and ask whether it is right. One question at a time, each with your recommendation.
- Where a choice of technology is real, show the options and what each costs before you recommend one. Read the `dev-standards-handbook` topics a choice touches first.
- A section that is this repo's own holds only what the owner agreed. If little was agreed, it is short.

**A repo that already has code**

- Describe what is there. Its stack, layout, checks and environments are read from the repo and confirmed with the owner. They are not replaced.
- Where the repo departs from a "keep" section, show the owner the difference. It is changed now, or made a ticket, or the kept text gives way on their yes (rule 3).
- The context files can be built backwards from the code, as far as the owner wants: the vocabulary drafted from its names, and an ADR only for a choice that was hard to reverse and would still surprise a newcomer.
- If the repo holds notes or instruction files of its own, show the owner what is there and agree what moves into the context files.

**How a setup ends**

- The setup's own files land as any document change will once the repo has a `main` to branch from: in a worktree under `.claude/worktrees/`, then a pull request. In a repo with no commits yet they are the first commit on `main`, made before `.claude/worktrees/` exists. Once that folder is there, the write guard refuses every edit and commit in the main folder.
- The checks the new file describes are built and proved before any product code is written: the commit hook, CI and the rules that protect `main`. Each is proved once, by something it must refuse.
- The hooks are proved from the repo: an edit in the main folder is refused, and a new session is shown the domain document.
- Run the check on the finished repo, `python3 -I <this skill's folder>/scripts/check-setup.py <the repo's folder>`, and show the owner what it marks. A line marked DIFF is a kept text that is not the demo's: it should trace to a yes they gave. Run again later, the check shows where the repo has moved away from the demo, which is where a second run of this skill can start.
- A `README.md`, if the repo has none, once there is something to run.
- One ticket that records the sitting. Then the first epics, agreed with the owner, and the setup's own tickets filed under them.

**Changing a repo's checks later**

- Design first, then change one thing at a time.
- No check is switched off, loosened or moved without the owner's explicit yes.
- The old check stays on until the new one passes.
- Whoever pushes owns what breaks.

**A product that is deployed, or about to go live.** The first version's pipeline guide is kept for reference in the skills repo's archive: [git-and-cicd.md](../_archive/set-up-sdlc-old/v1/git-and-cicd.md). It says what integration, pre-production and production each add. It is reading, not instruction.
