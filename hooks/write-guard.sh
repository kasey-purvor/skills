#!/usr/bin/env bash
#
# write-guard.sh — Claude Code PreToolUse guard: NO DEVELOPMENT IN THE MAIN CLONE.
#
# Companion to orient-gate.sh. Orientation (reading) on a fresh `main` is fine —
# orient-gate keeps it current. But WORK must happen in a per-ticket worktree, never
# in the main clone. This blocks file edits / commits whose target repo is sitting
# on `main`, and routes you to cut a worktree.
#
# Why `branch == main` identifies the main clone: a branch can be checked out in only
# one worktree, and AGENTS.md branches every worktree off origin/main with a
# `<user>/<ticket-id>-<slug>` name — so `main` is *only ever* checked out in the primary
# clone. No need to compare git-dir vs git-common-dir.
#
# Matcher (in settings.json): "Edit|Write|MultiEdit|NotebookEdit|Bash"
#   - Edit/Write/MultiEdit/NotebookEdit : judged by the TARGET file's repo.
#   - Bash                              : self-filters to `git commit`, judged by cwd's repo.
#
# Opt-in: only fires for repos that use the worktree workflow, detected by a
# `.claude/worktrees/` dir at the repo root. Tooling repos without it (e.g. this
# claude-hooks repo) are exempt, so editing them on `main` is never blocked.
#
# Fail-open on any internal error. Bypass one call with CLAUDE_SKIP_WRITE_GUARD=1.
#
set -uo pipefail
log() { [ -n "${CLAUDE_HOOK_DEBUG_LOG:-}" ] && printf '[write-guard] %s\n' "$*" >>"$CLAUDE_HOOK_DEBUG_LOG"; return 0; }

# --- deliberate bypass ------------------------------------------------------
[ -n "${CLAUDE_SKIP_WRITE_GUARD:-}" ] && { log "bypassed via env"; exit 0; }

# --- read hook input --------------------------------------------------------
command -v jq >/dev/null 2>&1 || { log "no jq -> fail-open"; exit 0; }
input=$(cat)
tool=$(printf '%s' "$input" | jq -r '.tool_name // empty')
cwd=$(printf '%s'  "$input" | jq -r '.cwd        // empty')
[ -z "$cwd" ] && cwd="$PWD"

# --- which path's repo do we judge? -----------------------------------------
# Edits judge the target file; `git commit` judges cwd. Everything else passes.
case "$tool" in
  Edit|Write|MultiEdit)
    target=$(printf '%s' "$input" | jq -r '.tool_input.file_path // empty')
    judge_dir=$(dirname "$target" 2>/dev/null) ;;
  NotebookEdit)
    target=$(printf '%s' "$input" | jq -r '.tool_input.notebook_path // .tool_input.file_path // empty')
    judge_dir=$(dirname "$target" 2>/dev/null) ;;
  Bash)
    cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // empty')
    # Only a real `git commit` invocation (allowing `git -c x.y=z commit`, `git -C p commit`).
    printf '%s' "$cmd" | grep -qE '(^|[;&|]|&&|\|\|)[[:space:]]*git[[:space:]]([^;&|]*[[:space:]])?commit([[:space:]]|$)' \
      || { log "bash not git-commit -> allow"; exit 0; }
    # The commit's target repo may differ from cwd. The harness can reset cwd to the
    # main clone before each call, so a legit worktree commit arrives as
    # `cd <wt> && git commit` (or `git -C <wt> commit`). Honour an explicit target —
    # a leading `cd <path>` or a `git -C <path>` — and only fall back to cwd.
    judge_dir="$cwd"
    cdp=$(printf '%s' "$cmd" | sed -nE 's/^[[:space:]]*cd[[:space:]]+"?([^"[:space:]&|;]+).*/\1/p')
    [ -n "$cdp" ] && judge_dir="$cdp"
    gcp=$(printf '%s' "$cmd" | grep -oE 'git[[:space:]]+-C[[:space:]]+"?[^"[:space:]]+' | head -1 | sed -E 's/^git[[:space:]]+-C[[:space:]]+"?//')
    [ -n "$gcp" ] && judge_dir="$gcp" ;;
  *) exit 0 ;;
esac
[ -z "$judge_dir" ] && { log "no path to judge -> allow"; exit 0; }

# --- resolve the repo that contains it --------------------------------------
toplevel=$(git -C "$judge_dir" rev-parse --show-toplevel 2>/dev/null) || { log "not a git repo -> allow"; exit 0; }
branch=$(git -C "$judge_dir" rev-parse --abbrev-ref HEAD 2>/dev/null || echo HEAD)

# On any branch other than main you're in a worktree (or a non-main checkout) — allow.
[ "$branch" = "main" ] || { log "branch=$branch (not main) -> allow"; exit 0; }

# Opt-in: only repos that use the worktree workflow. No .claude/worktrees -> exempt.
[ -d "$toplevel/.claude/worktrees" ] || { log "no .claude/worktrees in $toplevel -> allow (opts out)"; exit 0; }

deny() { printf '%s\n' "$1" >&2; exit 2; }   # exit 2 + stderr blocks PreToolUse
deny "🛑 No work in the main clone: '$toplevel' is on 'main' — the base you branch from. Reading/orienting here is fine, but editing or committing would develop on main. AGENTS.md: all building happens in a worktree, named for its ticket. Cut one off fresh origin/main:
    git worktree add .claude/worktrees/<ticket-id> -b <user>/<ticket-id>-<slug> origin/main
(for ticket ORG-123 that is .claude/worktrees/org-123 and <user>/org-123-<slug>)
Work with no ticket, such as a document change, drops the ticket id:
    git worktree add .claude/worktrees/<slug> -b <user>/<slug> origin/main
then cd into it and edit there. (Bypass once: CLAUDE_SKIP_WRITE_GUARD=1.)"
