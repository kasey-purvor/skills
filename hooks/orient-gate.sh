#!/usr/bin/env bash
#
# orient-gate.sh — Claude Code PreToolUse guard.
#
# Purpose: stop an agent (or human) from BUILDING A MENTAL MODEL on stale code.
# On the first code-investigation action (Read/Grep/Glob, or a file-reading Bash
# command) it checks the working base against a freshly-fetched origin/main. The
# main clone — only ever a base to branch from — is fast-forwarded to origin/main
# so orientation lands on current code; anything that can't be made current safely
# is blocked. Orientation must happen on a current base — reading
# stale code first and "fixing it later" doesn't undo the wrong mental model.
#
# Matcher (in settings.json): "Read|Grep|Glob|Bash"
#
# Behaviour:
#   - In the main clone on a 'main' behind origin/main  -> FAST-FORWARD to origin/main,
#     then ALLOW (main is only a base to branch from; an ff can't lose work). If it
#     can't fast-forward (local commits / divergence / dirty conflict) -> BLOCK.
#   - Detached HEAD                                     -> BLOCK (cut a branch).
#   - On a feature branch behind origin/main            -> BLOCK (merge origin/main).
#   - Up to date (or not in a git repo)                 -> ALLOW, and remember
#     for this (session, worktree, branch) so later reads are instant.
#
# Reading on a *fresh* main is fine — orientation only needs current code, and a
# worktree doesn't make code fresh, a fresh base does. WORK (edits/commits) on the
# main clone is a separate concern, blocked by write-guard.sh (cut a worktree).
#
# Fail-open by design: any internal problem (no jq, not a repo, offline fetch)
# ALLOWS the tool, so a flaky guard never bricks a session. Only a *confirmed*
# stale base blocks. Bypass one call deliberately with CLAUDE_SKIP_ORIENT_GATE=1.
#
set -uo pipefail

# --- optional debug log -----------------------------------------------------
log() { [ -n "${CLAUDE_HOOK_DEBUG_LOG:-}" ] && printf '[orient-gate] %s\n' "$*" >>"$CLAUDE_HOOK_DEBUG_LOG"; return 0; }

# --- deliberate bypass ------------------------------------------------------
[ -n "${CLAUDE_SKIP_ORIENT_GATE:-}" ] && { log "bypassed via env"; exit 0; }

# --- read hook input --------------------------------------------------------
command -v jq >/dev/null 2>&1 || { log "no jq -> fail-open"; exit 0; }
input=$(cat)
tool=$(printf '%s' "$input"  | jq -r '.tool_name      // empty')
cwd=$(printf '%s'  "$input"  | jq -r '.cwd            // empty')
session=$(printf '%s' "$input" | jq -r '.session_id   // "nosession"')
cmd=$(printf '%s'  "$input"  | jq -r '.tool_input.command // empty')   # Bash only
[ -z "$cwd" ] && cwd="$PWD"
# For the debug log only: what Claude Code says about the agent that made the call, and the
# names of every field it gave. Worked out only when the log is switched on.
[ -n "${CLAUDE_HOOK_DEBUG_LOG:-}" ] && log "from: agent_type=$(printf '%s' "$input" | jq -r '.agent_type // "-"') agent_id=$(printf '%s' "$input" | jq -r '.agent_id // "-"') session=$session cwd=$cwd fields=$(printf '%s' "$input" | jq -r 'keys | join(",")')"

# --- is this call "code investigation" that should be gated? ----------------
# Read/Grep/Glob: always. Bash: only file-reading commands. Git / cd / pwd /
# mkdir / build / test are NOT investigation — and crucially the git commands
# needed to FIX a block (fetch, worktree, switch, merge) must always pass.
is_investigation() {
  case "$tool" in
    Read|Grep|Glob) return 0 ;;
    Bash)
      # A leading `git ...` / cd / pwd / mkdir invocation is navigation/remediation.
      printf '%s' "$cmd" | grep -qE '^[[:space:]]*(git|cd|pwd|mkdir|export)([[:space:]]|$)' && return 1
      # Otherwise, trigger if a file-reading command appears at a command position.
      printf '%s' "$cmd" | grep -qE '(^|[;&|]|&&|\|\|)[[:space:]]*(grep|rg|cat|less|more|head|tail|sed|awk|find|fd|bat|tree|ls)([[:space:]]|$)' && return 0
      return 1 ;;
    *) return 1 ;;
  esac
}
is_investigation || { log "tool=$tool not investigation -> allow"; exit 0; }

# --- must be in a git repo to have anything to orient against ---------------
toplevel=$(git -C "$cwd" rev-parse --show-toplevel 2>/dev/null) || { log "not a git repo -> allow"; exit 0; }
branch=$(git -C "$cwd" rev-parse --abbrev-ref HEAD 2>/dev/null || echo HEAD)

# --- fast path: already oriented for this (session, worktree, branch) -------
key=$(printf '%s' "${session}:${toplevel}:${branch}" | (sha1sum 2>/dev/null || shasum 2>/dev/null) | cut -c1-16)
marker="${TMPDIR:-/tmp}/claude-orient-${key}.ok"
[ -f "$marker" ] && { log "marker hit ($branch) -> allow"; exit 0; }

# --- refresh remote refs (best-effort, timed). Offline => fail-open ---------
if ! timeout 20 git -C "$cwd" fetch --quiet origin 2>/dev/null; then
  log "fetch failed (offline?) -> allow without marking"
  exit 0
fi

behind=$(git -C "$cwd" rev-list --count "HEAD..origin/main" 2>/dev/null || echo 0)
[ -z "$behind" ] && behind=0

deny() { printf '%s\n' "$1" >&2; exit 2; }   # exit 2 + stderr blocks PreToolUse

if [ "$branch" = "HEAD" ]; then
  deny "🛑 Orientation: HEAD is detached — you're about to investigate code on no branch. Cut a branch off fresh main first, then orient inside it:
    git fetch origin && git switch -c <user>/<ticket-id>-<slug> origin/main
(Deliberate? bypass this one call with CLAUDE_SKIP_ORIENT_GATE=1.)"
fi

if [ "$branch" = "main" ] && [ "$behind" -gt 0 ]; then
  # The main clone is only ever a base to branch from, so bring it current
  # automatically instead of blocking. A fast-forward can't lose work (main must
  # never carry local commits — AGENTS.md), and orientation then lands on fresh
  # code. If ff is impossible (local commits, divergence, or a dirty tree that
  # would be overwritten), main isn't a clean base — block and let a human resolve.
  if git -C "$cwd" merge --ff-only origin/main >/dev/null 2>&1; then
    log "auto-fast-forwarded main (+${behind}) -> allow + mark"
  else
    deny "🛑 Orientation: 'main' is ${behind} commit(s) behind origin/main and can't be fast-forwarded — it has local commits, has diverged, or has uncommitted changes that would be overwritten. The main clone must stay a clean base you branch from (AGENTS.md: all building happens in a worktree, never in the main folder). Inspect and resolve:
    git -C \"$cwd\" status                            # uncommitted changes?
    git -C \"$cwd\" log --oneline origin/main..HEAD   # local commits on main?
then retry. (Bypass once: CLAUDE_SKIP_ORIENT_GATE=1.)"
  fi
fi

if [ "$branch" != "main" ] && [ "$behind" -gt 0 ]; then
  deny "🛑 Orientation: branch '${branch}' is ${behind} commit(s) behind origin/main. Update before you orient/edit so you reason against current code:
    git fetch origin && git merge origin/main
(Bypass once: CLAUDE_SKIP_ORIENT_GATE=1.)"
fi

# Up to date (or on up-to-date main). Remember and allow.
: >"$marker"
log "oriented ($branch, behind=$behind) -> allow + mark"
exit 0
