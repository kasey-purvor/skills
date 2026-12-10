# Subagents

The definitions of the subagents a Claude Code session can send. They are not skills: they live in this repo only so that the agent tooling is kept in one place.

## Why they are not loaded as skills

Claude Code takes a folder in `skills/` as a skill only when a `SKILL.md` sits directly inside it, and Codex, which reads this repo through `~/.agents/skills`, loads only files named `SKILL.md`. Nothing in this folder is named `SKILL.md`, so neither tool loads it as a skill. Keep it that way.

## How Claude Code finds them

- `~/.claude/agents` is a link to this folder. `~/.claude-work/agents` and `~/.claude-freelance/agents` link to `~/.claude/agents`, so every profile uses this one set.
- Claude Code reads each `.md` file here as a definition: the frontmatter (`name`, `description`, `model`, `effort`, `color`, and for the builder `skills`), then the prompt the subagent is given. A `.md` file with no frontmatter, such as this README, is skipped.
- The reviewers and the builder load their procedures from this repo's skills by path, through `/home/kasey/.agents/skills/`. Moving this repo breaks those paths.

## The definitions

| File | What it does | What it works from |
| --- | --- | --- |
| `builder.md` | Builds the tickets in its brief, tests first, in its own worktree, and reports with evidence. | `superpower-test-driven-development`, `superpower-verification-before-completion` and `dev-standards-handbook`, preloaded; `verify-frontend-change` for a visible change. |
| `ticket-reviewer.md` | Reviews a finished change against its ticket, its tests and the handbook. | `review-code-change/against-ticket.md` |
| `bug-hunter.md` | Reads the code of a finished change, looking for bugs. | `review-code-change/bug-hunt.md` |
| `frontend-verifier.md` | Drives the running app through the journeys a change affects. It fixes nothing. | `verify-frontend-change` |

## On another machine

- Link `~/.claude/agents` to this folder, or copy the `.md` files into it.
- **The paths need adjusting.** Each definition loads its procedure from `/home/kasey/.agents/skills/...`, a path on Kasey's machine: it is this repo, reached through a `~/.agents/skills` link. Change them to wherever this repo is cloned; `grep -rn /home/kasey` in this folder finds every one. An agent doing the setup can work them out.
- They need the skills in this repo, and Claude Code's Linear and Playwright plugins: the builder and the ticket reviewer read their tickets from Linear, and the browser checks drive Playwright.
