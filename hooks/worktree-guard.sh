#!/usr/bin/env bash
#
# worktree-guard.sh — Claude Code PreToolUse guard for `git worktree add`.
#
# Enforces that a worktree is "born correct" — almost nothing about a worktree is
# cheap to fix after creation (wrong base/name/place => delete and re-cut).
#
# Matcher (in settings.json): "Bash"  (it self-filters to `git worktree add`)
#
# What it does, and how hard:
#   HARD BLOCK (exit 2) — objective, expensive-to-fix-late correctness:
#     • location : path must live under .claude/worktrees/<ticket-id>     (AGENTS.md)
#     • freshness: an explicit `origin/main` start-point is required, AND
#                  `git fetch origin` is run so that base is current       (AGENTS.md)
#     • anti-dup : refuse to re-cut a branch that already has a worktree   (AGENTS.md)
#     • id clash : a ticket id present in BOTH the branch and the dir name
#                  that DISAGREE (a silent ticket-panel breaker)           (AGENTS.md)
#   ALLOW + REMINDER (exit 0 + injected note) — judgement calls, never blocked:
#     • no ticket id at all      -> legitimate no-ticket work (e.g. a doc
#                                   upload); allowed, with a nudge toward the
#                                   <user>/<ticket-id>-<slug> convention.
#     • branch has an id, dir
#       doesn't carry it          -> allowed, with a nudge to name the dir for the ticket.
#
# The ticket id is PREFIX-AGNOSTIC: any <letters>-<number> token (con-8, clo-372,
# abc-4). It adapts to whatever Linear workspace/team key is in play with no
# config and no network call — the guard checks the id is PRESENT and CONSISTENT
# (branch id == dir id), not that the ticket exists.
#
# Fail-open on internal errors. Bypass one call with CLAUDE_SKIP_WORKTREE_GUARD=1
# (must be exported into Claude Code's env — an inline `VAR=1 cmd` does NOT reach
# this hook; for one-off no-ticket work, the no-id reminder path already allows it).
#
set -uo pipefail
log() { [ -n "${CLAUDE_HOOK_DEBUG_LOG:-}" ] && printf '[worktree-guard] %s\n' "$*" >>"$CLAUDE_HOOK_DEBUG_LOG"; return 0; }

command -v jq >/dev/null 2>&1 || { log "no jq -> fail-open"; exit 0; }
input=$(cat)
cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // empty')
cwd=$(printf '%s' "$input" | jq -r '.cwd // empty')
[ -z "$cwd" ] && cwd="$PWD"

# Only act on `git worktree add`; everything else passes untouched.
printf '%s' "$cmd" | grep -qE 'git[[:space:]]+worktree[[:space:]]+add' || exit 0
[ -n "${CLAUDE_SKIP_WORKTREE_GUARD:-}" ] && { log "bypassed via env"; exit 0; }

deny()   { printf '%s\n' "$1" >&2; exit 2; }                                                                                    # exit 2 => block; stderr shown to the agent
remind() { jq -nc --arg r "$1" '{hookSpecificOutput:{hookEventName:"PreToolUse",additionalContext:$r},suppressOutput:true}'; }   # exit 0 => allow; note injected to the agent

# --- location (hard block) --------------------------------------------------
if ! printf '%s' "$cmd" | grep -qF 'worktrees/'; then
  deny "🛑 Worktree location: worktrees MUST live under .claude/worktrees/, named for the ticket (AGENTS.md), never a repo sibling. Re-run as:
    git worktree add .claude/worktrees/<ticket-id> -b <user>/<ticket-id>-<slug> origin/main
(for ticket ORG-123 that is .claude/worktrees/org-123 and <user>/org-123-<slug>)"
fi

# --- freshness: explicit origin/main base (hard block) ----------------------
if ! printf '%s' "$cmd" | grep -qE '(^|[[:space:]])origin/main([[:space:]]|$)'; then
  deny "🛑 Worktree base: cut new branches off a fresh origin/main, explicitly (AGENTS.md). Your command has no 'origin/main' start-point, so it would branch from the current (possibly stale) HEAD or local main. Re-run as:
    git worktree add <path> -b <branch> origin/main"
fi

# --- parse -b <branch> and the worktree path --------------------------------
branch=$(printf '%s' "$cmd" | grep -oE '(-b|-B)[[:space:]]+[^[:space:]]+' | head -1 | sed -E 's/^-[bB][[:space:]]+//')
path=$(printf '%s' "$cmd"   | grep -oE '\.claude/worktrees/[^[:space:]]+' | head -1)
[ -z "$branch" ] && deny "🛑 Worktree branch: always create the branch explicitly with -b <user>/<ticket-id>-<slug> (AGENTS.md)."

# --- anti-dup: branch already checked out in another worktree (hard block) --
if git -C "$cwd" worktree list --porcelain 2>/dev/null | grep -qxF "branch refs/heads/$branch"; then
  existing=$(git -C "$cwd" worktree list 2>/dev/null | grep -F "[$branch]" | awk '{print $1}')
  deny "🛑 Duplicate worktree: branch '$branch' is already checked out${existing:+ at $existing}. A branch lives in one worktree — RESUME that slot, don't cut a second (AGENTS.md)."
fi

# --- ticket id: prefix-agnostic; advisory EXCEPT an active mismatch ---------
bid=$(printf '%s' "$branch" | grep -oiE '[a-z]{2,}-[0-9]+' | head -1)
pid=$(printf '%s' "$path"   | grep -oiE '[a-z]{2,}-[0-9]+' | head -1)

reminder=""
if [ -z "$bid" ]; then
  # No ticket id anywhere -> legitimate no-ticket work (doc upload, chore). Allow + nudge.
  reminder="worktree-guard: branch '$branch' carries no ticket id. If this is ticketed work, name it <user>/<ticket-id>-<slug> (for ticket ORG-123 that is <user>/org-123-<slug>; <user> is your GitHub login in lower case) so the ticket panel detects it. If it's genuinely no-ticket (doc upload, chore), carry on."
elif [ -n "$pid" ] && [ "$(printf '%s' "$pid" | tr A-Z a-z)" != "$(printf '%s' "$bid" | tr A-Z a-z)" ]; then
  # id present in BOTH but they DISAGREE -> silent panel breaker -> hard block.
  deny "🛑 Worktree/branch id mismatch: directory '$path' (id: $pid) vs branch '$branch' (id: $bid). The worktree folder is named for the ticket its branch is for (AGENTS.md), so the two ids must match; the ticket panel relies on it."
elif [ -z "$pid" ]; then
  # branch has an id, dir doesn't carry it -> allow, but nudge to name the dir with it.
  reminder="worktree-guard: branch id is '$bid' but the worktree dir '${path:-<none>}' has no matching id. Prefer .claude/worktrees/$bid so the panel matches both branch and dir. Proceeding."
fi

# --- freshness (cont.): refresh origin so the allowed add cuts from current code
timeout 20 git -C "$cwd" fetch --quiet origin 2>/dev/null || log "fetch failed (offline?) — allowing anyway"

[ -n "$reminder" ] && remind "$reminder"
log "worktree add OK: branch=$branch path=$path bid=${bid:-none} pid=${pid:-none}"
exit 0
