---
name: set-up-sdlc
description: Sets up a repo for this agent workflow with its owner. Writes the repo's agent instructions file (AGENTS.md) from a demo, copies in the domain document and creates the context files, so that the shared skills, the builder, the reviewers and the hooks work there. Use when setting up a new repo, bringing a repo that already has code into the workflow, or when a repo's setup has stopped fitting the project and is due another look.
disable-model-invocation: true
---

# Set up a repo

The shared skills, the subagents and the hooks hold no copy of the rules they work by. They read each repo's own `AGENTS.md`. A setup gives a repo that file, the domain document and the context files, worked out with the repo's owner, who is "the human" in the repo's files.

## How to work

Read [the demo](./AGENTS-demo.md) and [the domain document](./domain.md), and look at the repo. Then go through the demo with the owner, section by section. The note under a heading says which of two kinds the section is:

- **Anchored.** The subagent definitions, the shared skills or the hooks read it. It is highly unlikely to change, but it is not a strict rule. Confirm it in a line and move on. If the owner wants it changed, say first what reads it.
- **This repo's own.** Grill it against this application: what does the application need here, does the example's shape fit it, and what is missing? Think about the application before the document, and rewrite what does not fit. In a repo that already has code, describe what is there.

Add a section wherever the application needs one. Whatever the owner leaves for later goes in the table at the foot of the file, "What this setup still lacks", with the moment to raise it. It is not made a ticket.

Write the repo's file from what the two of you settle, and nothing before the owner's yes. A setup writes only inside the repo.

## Three rules

1. **The skill may be run again on a repo.** A second run finds what brought the owner back, asks nothing the repo's files already answer, and changes only that part.
2. **Nothing comes from another repo unless the owner says so:** not a fact, a setting, wording or a choice. Say so in the brief of any subagent you send.
3. **No rule the setup states is dropped or loosened without the owner's yes.**

## What a setup leaves behind

- **`AGENTS.md`** at the repo's root, with no note and no double brace left in it.
- **`docs/agents/domain.md`**, identical to [domain.md](./domain.md).
- **The context files,** copied from [placeholders/](./placeholders/) where the repo has none.
- **A `.claude/worktrees/` folder,** kept out of git. Make it last: once it is there, the write guard refuses every edit in the main folder.
- **The four hooks,** registered on the machine: the orient gate, the write guard, the worktree guard and the context hook. If one is missing, tell the owner. A setup does not install it.

What the file says exists must exist: build and prove each check it describes, or give it a row in "What this setup still lacks".

Then run `python3 -I <this skill's folder>/scripts/check-setup.py <the repo's folder>` and show the owner what it marks. DIFF marks where the repo's file differs from an anchored section, which should trace to a yes they gave.

The demo's pipeline picture is drawn from [pipeline-demo.d2](./pipeline-demo.d2).
