# Hooks

The hooks Claude Code runs on this machine, one of which Codex runs too. They are not
skills: they live in this repo only so that the agent tooling is kept in one place.
Claude Code takes a folder in `skills/` as a skill only when a `SKILL.md` sits directly
inside it, and Codex loads only files named `SKILL.md`. Nothing in this folder is named
`SKILL.md`, so neither tool loads it as a skill. Keep it that way.

What they do:

- Three `PreToolUse` guards enforce the working rule from a repo's `AGENTS.md`,
  because prose alone doesn't force adherence: **orient on a fresh `main`, then do the
  work in a per-ticket worktree (never on the main clone).**
- Two `SessionStart` hooks put context in front of the main agent when a session starts.
  One of them, `context-inject.py`, is also a `SubagentStart` hook, so that a builder,
  a ticket reviewer and a frontend verifier start with the same context.

## The guards

| Script | Matcher | What it enforces |
|---|---|---|
| `orient-gate.sh` | `Read\|Grep\|Glob\|Bash` | Keeps code investigation on a current base. Stale `main` clone → **fast-forwards to `origin/main`, then allows** (a worktree doesn't make code fresh — a fresh base does); blocks only if it can't ff (local commits / divergence / dirty). Detached HEAD → block; feature branch behind `main` → block (merge first). |
| `write-guard.sh` | `Edit\|Write\|MultiEdit\|NotebookEdit\|Bash` (self-filters to edits + `git commit`) | No development in the main clone. Blocks an edit/commit whose target repo is on `main` **and** has a `.claude/worktrees/` dir (opt-in, so tooling repos are exempt). Reading on `main` stays free — work goes in a worktree: one per ticket, or one named for the work when it has no ticket. The block message gives both commands. |
| `worktree-guard.sh` | `Bash` (self-filters to `git worktree add`) | A worktree is born correct. **Blocks**: a path not under `.claude/worktrees/`, no explicit `origin/main` start-point, no `-b <branch>`, a branch already checked out in another worktree, or a ticket id in both the branch and the dir name that disagree. **Allows with a reminder**: a branch with no ticket id (no-ticket work is legitimate), or a branch id the dir name doesn't carry. A ticket id is any `<letters>-<number>` (`clo-372`, `org-12`). Fetches `origin` before it allows. |

## superpower-using-superpowers-session-start.sh (a `SessionStart` hook)

Injects the vendored `superpower-using-superpowers` skill (`~/.claude/skills/superpower-using-superpowers/SKILL.md`) as session context, in place of the superpowers plugin's own session-start hook, since that plugin is disabled.

## context-inject.py (a `SessionStart` and `SubagentStart` hook, not a guard)

Puts a repo's context files in front of the main agent at session start, and in front
of a builder, a ticket reviewer or a frontend verifier when it starts, trimmed: the domain document, the
vocabulary, the rulings, the pitfalls, ADR titles and the handbook's shared pitfalls.
Where a repo has no term, no ruling in force, no pitfall or no ADR, the text says so in one
line, so that an agent can tell "none" from "not shown" without opening the file.
It does nothing unless the repo has `docs/agents/domain.md`, so it is registered once,
globally. Its header says what it prints and how it trims.

- Claude Code shows only a 2 KB preview of one hook command's text once it passes
  about 10,000 characters, and each command gets its own 10,000. So the script splits
  its text into parts and is registered once for each part, under one matcher
  (`startup|clear|compact`):
  `python3 ~/.claude/hooks/context-inject.py --part 1/32` ... `--part 32/32`.
  A part the text does not need prints nothing. The parts arrive in any order, so each
  says which it is.
- The default budget is 80,000 estimated tokens across 32 parts. To change the number
  of parts, update every command in both registrations. If the text exceeds the budget
  or needs more parts than are available, the largest file gives way to a summary
  (an entry file to its tags with counts). When the token budget is exceeded, the first
  part tells the main agent to notify the user. A subagent relays the alert to its parent.
- `SessionStart` runs for the main session only. So the same 32 commands are also
  registered for `SubagentStart`, with no matcher. There the script prints only for the
  agent types `builder`, `ticket-reviewer` and `frontend-verifier` (the `SUBAGENTS` line in
  the script), and nothing for any other subagent. The bug hunter (`bug-hunter`) is left out
  on purpose: it reads only the code of a change. `code-reviewer`, the ticket reviewer's type
  until 30 November 2026, is still on the list for sessions that started before then. Keep the two sets of commands the same, so that a
  builder is shown what the main agent is shown.
- The files are read in the folder the session is in, and a subagent may be sent to work
  in another repo. So a subagent's text opens by naming the repo's main folder (the one
  its worktrees are worktrees of), and says to set the text aside if the work is in
  another repo. The main agent's text does not.
- A matcher cannot make that choice. A subagent spawned with a name runs as a teammate,
  and Claude Code then gives the hook the name in place of the type. The script looks the
  name up in the session's team file: `teams/session-<first 8 characters of the session
  id>/config.json` under the profile's config folder, newest entry of a name first.
- After `/clear` a session has a new id, and Claude Code keeps the team's folder under the
  id the process started with. So when no folder carries the id the hook is given, the
  script takes the team led by the Claude Code process that runs it: the `pid` in the
  file's `leadProcess`, against `CLAUDE_PID`. A killed session leaves its folder behind
  and a process id can be used again, so the file's `procStart` must also be the start
  time of that process (field 22 of `/proc/<pid>/stat`), where that can be read. If more
  than one team still fits, none is used.
- The team file is Claude Code's own, and agent teams are marked experimental. If it is
  missing or changes shape, a named subagent is given nothing; the builder definition and
  the ticket reviewer's file say what the agent does then.

## Design (the guards)

- **Block = `exit 2` + stderr** (fed back to the model as the remediation).
- **Remind = `exit 0` + `additionalContext` on stdout** (worktree-guard only): the call
  goes ahead and the model sees the note.
- **Fail-open**: no `jq` / not a git repo / offline `fetch` → *allow*. A flaky guard
  never bricks a session; only a *confirmed* stale base blocks.
- **Freshness vs isolation are split**: `orient-gate` keeps *reads* on current code
  (freshness); `write-guard` keeps *writes* off the main clone (isolation). Decoupling
  them is what lets you orient on `main` before a ticket exists, then cut the worktree
  only when work begins.
- **Marker** (`$TMPDIR/claude-orient-<hash>.ok`, orient-gate only) keyed by (session,
  worktree, branch): the `fetch`/ff runs once per context, then reads are instant.
  Subagents share the session id, so once the main loop orients, subagent reads pass.
- **Bypass**: `CLAUDE_SKIP_ORIENT_GATE=1` / `CLAUDE_SKIP_WRITE_GUARD=1` /
  `CLAUDE_SKIP_WORKTREE_GUARD=1`, set in the environment Claude Code runs in. It covers
  every call while it is set. An inline `VAR=1 cmd` in a Bash command does not reach
  the hook.
- **Debug**: set `CLAUDE_HOOK_DEBUG_LOG=/path/to/log`.

## Install

`~/.claude/hooks` is a link to this folder, and each script is registered in
`~/.claude/settings.json`. `~/.claude-work/settings.json` and
`~/.claude-freelance/settings.json` are links to that file, so one settings file
serves all three profiles. Codex runs `context-inject.py` as well: each Codex profile's
`hooks.json` registers it through the same `~/.claude/hooks` path. The settings file's
`hooks` key, with each set of 32 `context-inject.py` commands shortened:

```json
"hooks": {
  "Notification": [
    { "matcher": "idle_prompt",
      "hooks": [{ "type": "command", "command": "powershell.exe -NoProfile -Command \"[System.Media.SystemSounds]::Exclamation.Play()\"", "timeout": 5 }] }
  ],
  "SessionStart": [
    { "matcher": "startup|clear|compact",
      "hooks": [{ "type": "command", "command": "bash ~/.claude/hooks/superpower-using-superpowers-session-start.sh", "async": false }] },
    { "matcher": "startup|clear|compact",
      "hooks": [
        { "type": "command", "command": "python3 ~/.claude/hooks/context-inject.py --part 1/32", "timeout": 10, "statusMessage": "Reading the repo's context files" },
        … the same for --part 2/32 to --part 31/32 …
        { "type": "command", "command": "python3 ~/.claude/hooks/context-inject.py --part 32/32", "timeout": 10, "statusMessage": "Reading the repo's context files" }
      ] }
  ],
  "PreToolUse": [
    { "matcher": "Read|Grep|Glob|Bash",
      "hooks": [{ "type": "command", "command": "bash ~/.claude/hooks/orient-gate.sh", "timeout": 30, "statusMessage": "Checking orientation vs origin/main" }] },
    { "matcher": "Edit|Write|MultiEdit|NotebookEdit|Bash",
      "hooks": [{ "type": "command", "command": "bash ~/.claude/hooks/write-guard.sh", "timeout": 30, "statusMessage": "Checking no work in main clone" }] },
    { "matcher": "Bash",
      "hooks": [{ "type": "command", "command": "bash ~/.claude/hooks/worktree-guard.sh", "timeout": 30, "statusMessage": "Checking worktree is born correct" }] }
  ],
  "SubagentStart": [
    { "hooks": [
        { "type": "command", "command": "python3 ~/.claude/hooks/context-inject.py --part 1/32", "timeout": 10 },
        … the same for --part 2/32 to --part 31/32 …
        { "type": "command", "command": "python3 ~/.claude/hooks/context-inject.py --part 32/32", "timeout": 10 }
      ] }
  ]
}
```

The `Notification` hook is a one-line command in the settings file, not a script here:
it plays the Windows exclamation sound when Claude Code is waiting for input.

## On another machine

- Link `~/.claude/hooks` to this folder, and register the scripts in
  `~/.claude/settings.json` as the Install section shows, writing out every `--part`
  line in full. The `Notification` hook plays a Windows sound and is optional.
- **The paths may need adjusting.** They follow Kasey's layout: the settings commands
  call `~/.claude/hooks/`, `superpower-using-superpowers-session-start.sh` reads
  `~/.claude/skills/superpower-using-superpowers/SKILL.md`, and `context-inject.py`
  reads the handbook from `~/.claude/skills/dev-standards-handbook/topics`
  (`CLAUDE_CONTEXT_HANDBOOK` overrides it). With this repo cloned to `~/.claude/skills`
  they work unchanged; anywhere else, an agent doing the setup can work them out.
- They need `git`, `jq` and `python3`. Run `bash test.sh` afterwards to check them.
- `orient-gate.sh` acts in every git repo: it fast-forwards a `main` clone that is behind
  `origin/main`, and refuses reads on a branch that is behind `main`. The write guard acts
  only in a repo with a `.claude/worktrees/` folder, and `context-inject.py` only in one
  with `docs/agents/domain.md`. The `set-up-sdlc` skill sets a repo up for both.

## Test

`bash test.sh` — builds throwaway repos with a local bare "origin" (offline) in a temp
folder, removed on exit. It checks every block, allow and reminder path of the three
guards, and what `context-inject.py` prints: the trimming, the budget, the parts, and
which subagents are given the text.
It needs `git`, `jq` and `python3`. The superpowers hook has no tests.
