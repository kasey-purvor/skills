#!/usr/bin/env bash
# Test harness for orient-gate.sh, worktree-guard.sh, write-guard.sh and context-inject.py.
# Builds throwaway repos with a local bare "origin" so git fetch works offline.
#
# Input goes to a script by here-string, never by pipe. Under `pipefail` a script that
# exits before reading its input (a bypass, say) closes the pipe early, and the
# pipeline then reports 141 instead of the script's own exit code.
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ORIENT="$HERE/orient-gate.sh"
WTG="$HERE/worktree-guard.sh"
WG="$HERE/write-guard.sh"
LAB="$(mktemp -d)"
export TMPDIR="$LAB/markers"; mkdir -p "$TMPDIR"
PASS=0; FAIL=0
trap 'rm -rf "$LAB"' EXIT

gitq() { git -C "$1" -c user.email=t@t -c user.name=t -c init.defaultBranch=main "${@:2}" >/dev/null 2>&1; }

# expect <name> <expected-exit> <actual-exit> [stderr]
expect() {
  if [ "$2" = "$3" ]; then PASS=$((PASS+1)); printf '  ✓ %s (exit %s)\n' "$1" "$3"
  else FAIL=$((FAIL+1)); printf '  ✗ %s — expected exit %s, got %s\n' "$1" "$2" "$3"; [ -n "${4:-}" ] && printf '      stderr: %s\n' "$(head -1 <<<"$4")"; fi
}
# has / lacks <name> <text>: whether OUT holds the text.
has()   { if grep -qF -- "$2" <<<"$OUT"; then PASS=$((PASS+1)); echo "  ✓ $1"; else FAIL=$((FAIL+1)); echo "  ✗ $1 — missing: $2"; fi; }
lacks() { if grep -qF -- "$2" <<<"$OUT"; then FAIL=$((FAIL+1)); echo "  ✗ $1 — should not hold: $2"; else PASS=$((PASS+1)); echo "  ✓ $1"; fi; }
run_orient() { # <json> -> sets RC, ERR
  ERR=$(bash "$ORIENT" <<<"$1" 2>&1 >/dev/null); RC=$?
}
run_wtg() { # <json> -> sets RC, ERR, RAW (stdout) and OUT (the reminder it injects; empty if none)
  ERR=$(bash "$WTG" <<<"$1" 2>&1 >"$LAB/wtg.out"); RC=$?
  RAW=$(cat "$LAB/wtg.out")
  OUT=$(jq -r 'select(.hookSpecificOutput.hookEventName == "PreToolUse") | .hookSpecificOutput.additionalContext // empty' <<<"$RAW" 2>/dev/null)
}
run_wg() {
  ERR=$(bash "$WG" <<<"$1" 2>&1 >/dev/null); RC=$?
}

# ---------------------------------------------------------------------------
# Build a local "origin" and a main clone that is BEHIND by 1 commit.
# ---------------------------------------------------------------------------
ORIGIN="$LAB/origin.git"; git init --bare -b main "$ORIGIN" >/dev/null 2>&1
SEED="$LAB/seed"; gitq . clone "$ORIGIN" "$SEED"
echo v1 > "$SEED/f"; gitq "$SEED" add -A; gitq "$SEED" commit -m c1; gitq "$SEED" push origin main

MAINCLONE="$LAB/mainclone"; gitq . clone "$ORIGIN" "$MAINCLONE"   # at c1
# advance origin to c2 via a second clone
ADV="$LAB/adv"; gitq . clone "$ORIGIN" "$ADV"; echo v2 > "$ADV/f"; gitq "$ADV" add -A; gitq "$ADV" commit -m c2; gitq "$ADV" push origin main

echo "── orient-gate ──────────────────────────────────────────"

# helper: a fresh main clone sitting 1 commit BEHIND origin (at c1; origin at c2)
behind_clone() { local d="$LAB/$1"; gitq . clone "$ORIGIN" "$d"; gitq "$d" reset --hard HEAD~1; echo "$d"; }

# 1. main clone behind + Read -> AUTO-FAST-FORWARD + allow, and main advances to c2
B1=$(behind_clone b1)
run_orient "{\"tool_name\":\"Read\",\"cwd\":\"$B1\",\"session_id\":\"s1\"}"
expect "main clone behind + Read -> auto-ff + allow" 0 "$RC" "$ERR"
[ "$(cat "$B1/f" 2>/dev/null)" = v2 ] && { PASS=$((PASS+1)); echo "  ✓ main fast-forwarded to origin (f=v2)"; } || { FAIL=$((FAIL+1)); echo "  ✗ main NOT fast-forwarded (f=$(cat "$B1/f" 2>/dev/null))"; }

# 2. main clone behind + Bash 'grep ...' -> AUTO-FAST-FORWARD + allow
B2=$(behind_clone b2)
run_orient "{\"tool_name\":\"Bash\",\"cwd\":\"$B2\",\"session_id\":\"s1b\",\"tool_input\":{\"command\":\"grep -r foo .\"}}"
expect "main clone behind + grep -> auto-ff + allow" 0 "$RC"

# 3. main clone behind WITH a local commit (diverged) -> can't ff -> BLOCK
DIV=$(behind_clone div); echo local > "$DIV/g"; gitq "$DIV" add -A; gitq "$DIV" commit -m local
run_orient "{\"tool_name\":\"Read\",\"cwd\":\"$DIV\",\"session_id\":\"s1c\"}"
expect "main clone diverged (local commit) -> block" 2 "$RC"

# 4. main clone behind WITH a dirty conflicting change -> can't ff -> BLOCK
DRT=$(behind_clone drt); echo dirty > "$DRT/f"   # uncommitted edit to the file c2 also touched
run_orient "{\"tool_name\":\"Read\",\"cwd\":\"$DRT\",\"session_id\":\"s1d\"}"
expect "main clone dirty (conflicting) -> block" 2 "$RC"

# 5. main clone, Bash 'git status' (remediation/nav) -> ALLOW (not investigation)
run_orient "{\"tool_name\":\"Bash\",\"cwd\":\"$MAINCLONE\",\"session_id\":\"s2\",\"tool_input\":{\"command\":\"git status\"}}"
expect "main clone + git status -> allow (not investigation)" 0 "$RC"

# 6. bypass env -> ALLOW even when behind (and without fast-forwarding)
BB=$(behind_clone bbypass)
ERR=$(CLAUDE_SKIP_ORIENT_GATE=1 bash "$ORIENT" <<<'{"tool_name":"Read","cwd":"'"$BB"'","session_id":"s2b"}' 2>&1 >/dev/null); RC=$?
expect "bypass env -> allow" 0 "$RC"
[ "$(cat "$BB/f" 2>/dev/null)" = v1 ] && { PASS=$((PASS+1)); echo "  ✓ bypass did NOT mutate (no ff; f=v1)"; } || { FAIL=$((FAIL+1)); echo "  ✗ bypass unexpectedly changed the tree"; }

# 7. up-to-date main + Read -> ALLOW + marker written (clear markers first to prove it)
gitq "$MAINCLONE" pull origin main
rm -f "$TMPDIR"/claude-orient-*.ok
run_orient "{\"tool_name\":\"Read\",\"cwd\":\"$MAINCLONE\",\"session_id\":\"s3\"}"
expect "main clone up-to-date + Read -> allow" 0 "$RC"
[ -n "$(ls "$TMPDIR"/claude-orient-*.ok 2>/dev/null)" ] && { PASS=$((PASS+1)); echo "  ✓ marker written on allow"; } || { FAIL=$((FAIL+1)); echo "  ✗ marker NOT written"; }

# 8. feature branch behind origin/main -> BLOCK
FEAT="$LAB/feat"; gitq . clone "$ORIGIN" "$FEAT"; gitq "$FEAT" reset --hard HEAD~1   # at c1 (behind c2)
gitq "$FEAT" switch -c someones/clo-1-thing
run_orient "{\"tool_name\":\"Grep\",\"cwd\":\"$FEAT\",\"session_id\":\"s4\"}"
expect "feature branch behind -> block (merge)" 2 "$RC"

# 9. detached HEAD -> BLOCK
DET="$LAB/det"; gitq . clone "$ORIGIN" "$DET"; sha=$(git -C "$DET" rev-parse HEAD); gitq "$DET" checkout "$sha"
run_orient "{\"tool_name\":\"Read\",\"cwd\":\"$DET\",\"session_id\":\"s5\"}"
expect "detached HEAD -> block" 2 "$RC"

# 10. not a git repo -> ALLOW
run_orient "{\"tool_name\":\"Read\",\"cwd\":\"$LAB\",\"session_id\":\"s6\"}"
expect "non-git dir -> allow" 0 "$RC"

# 11. non-investigation tool (WebFetch) -> ALLOW
run_orient "{\"tool_name\":\"WebFetch\",\"cwd\":\"$MAINCLONE\",\"session_id\":\"s7\"}"
expect "WebFetch -> allow (not gated)" 0 "$RC"

echo ""
echo "── worktree-guard ───────────────────────────────────────"
REPO="$MAINCLONE"  # any real repo for worktree list / fetch

wt() { printf '{"tool_name":"Bash","cwd":"'"$REPO"'","tool_input":{"command":"%s"}}' "$1"; }

# A. well-formed -> ALLOW, silently
run_wtg "$(wt 'git worktree add .claude/worktrees/clo-372 -b kaseypurvor/clo-372-tenant-delete origin/main')"
expect "well-formed worktree add -> allow" 0 "$RC" "$ERR"
[ -z "$RAW" ] && { PASS=$((PASS+1)); echo "  ✓ well-formed worktree add -> no reminder"; } || { FAIL=$((FAIL+1)); echo "  ✗ well-formed worktree add printed: $RAW"; }

# B. wrong location -> BLOCK
run_wtg "$(wt 'git worktree add ../people_guard-clo-372 -b kaseypurvor/clo-372-x origin/main')"
expect "sibling location -> block" 2 "$RC"

# C. missing origin/main start-point -> BLOCK
run_wtg "$(wt 'git worktree add .claude/worktrees/clo-372 -b kaseypurvor/clo-372-x')"
expect "no origin/main start-point -> block" 2 "$RC"

# D. start-point is stale local main -> BLOCK (no origin/main token)
run_wtg "$(wt 'git worktree add .claude/worktrees/clo-372 -b kaseypurvor/clo-372-x main')"
expect "local 'main' start-point -> block" 2 "$RC"

# E. branch with no ticket id -> ALLOW with a reminder. No-ticket work (a chore, a doc
#    upload) is legitimate, so the guard nudges toward <user>/<ticket-id>-<slug> and lets it through.
run_wtg "$(wt 'git worktree add .claude/worktrees/clo-372 -b my-cool-branch origin/main')"
expect "branch with no ticket id -> allow" 0 "$RC" "$ERR"
has "branch with no ticket id -> reminder to put the id in the branch" "branch 'my-cool-branch' carries no ticket id"
# The reminder names no account: the part before the slash is whichever GitHub login the terminal is in.
has "branch with no ticket id -> the reminder says what <user> is" "<user> is your GitHub login in lower case"
lacks "branch with no ticket id -> the reminder names no account" "kaseypurvor"

# F. dir/branch id mismatch -> BLOCK
run_wtg "$(wt 'git worktree add .claude/worktrees/clo-999 -b kaseypurvor/clo-372-x origin/main')"
expect "dir id != branch id -> block" 2 "$RC"

# G. multi-ticket branch -> ALLOW
run_wtg "$(wt 'git worktree add .claude/worktrees/clo-342-clo-343 -b kaseypurvor/clo-342-clo-343-combo origin/main')"
expect "multi-ticket branch -> allow" 0 "$RC" "$ERR"

# H. non-worktree command -> ALLOW (untouched)
run_wtg "$(wt 'npm test')"
expect "unrelated bash -> allow" 0 "$RC"

# I. duplicate branch -> BLOCK
gitq "$REPO" worktree add "$LAB/wt-dup" -b kaseypurvor/clo-500-dup HEAD
run_wtg "$(wt 'git worktree add .claude/worktrees/clo-500 -b kaseypurvor/clo-500-dup origin/main')"
expect "branch already in a worktree -> block" 2 "$RC"

# J. branch has an id, dir carries none -> ALLOW with a reminder to name the dir for it
run_wtg "$(wt 'git worktree add .claude/worktrees/tenant-delete -b kaseypurvor/clo-372-tenant-delete origin/main')"
expect "branch id, dir without an id -> allow" 0 "$RC" "$ERR"
has "branch id, dir without an id -> reminder to name the dir for the id" "Prefer .claude/worktrees/clo-372"

# K. a ticket id is any <letters>-<number>, not only clo-: another prefix, matching -> ALLOW, silently
run_wtg "$(wt 'git worktree add .claude/worktrees/org-12 -b kaseypurvor/org-12-scenario-cost origin/main')"
expect "another prefix (org-12), dir id = branch id -> allow" 0 "$RC" "$ERR"
[ -z "$RAW" ] && { PASS=$((PASS+1)); echo "  ✓ another prefix (org-12), dir id = branch id -> no reminder"; } || { FAIL=$((FAIL+1)); echo "  ✗ another prefix (org-12) printed: $RAW"; }

# K2. the part before the slash is a GitHub login, and a login may hold a hyphen
#     (kasey-thecloudassist, kasey-purvor, kasey-metacogai). It is never read as a ticket id:
#     with a ticket -> ALLOW, silently; with none -> ALLOW with the no-ticket reminder.
run_wtg "$(wt 'git worktree add .claude/worktrees/org-12 -b kasey-thecloudassist/org-12-scenario-cost origin/main')"
expect "login with a hyphen, with a ticket -> allow" 0 "$RC" "$ERR"
[ -z "$RAW" ] && { PASS=$((PASS+1)); echo "  ✓ login with a hyphen, with a ticket -> no reminder"; } || { FAIL=$((FAIL+1)); echo "  ✗ login with a hyphen, with a ticket, printed: $RAW"; }
run_wtg "$(wt 'git worktree add .claude/worktrees/branch-user-from-github -b kasey-thecloudassist/branch-user-from-github origin/main')"
expect "login with a hyphen, no ticket -> allow" 0 "$RC" "$ERR"
has "login with a hyphen, no ticket -> the no-ticket reminder" "branch 'kasey-thecloudassist/branch-user-from-github' carries no ticket id"

# L. another prefix, dir id != branch id -> BLOCK
run_wtg "$(wt 'git worktree add .claude/worktrees/org-13 -b kaseypurvor/org-12-scenario-cost origin/main')"
expect "another prefix, dir id (org-13) != branch id (org-12) -> block" 2 "$RC"

echo ""
echo "── write-guard ──────────────────────────────────────────"

# A "project" main clone that opts into the workflow (.claude/worktrees present),
# a worktree off it (feature branch), and a tooling repo on main that opts OUT.
PROJ="$LAB/proj"; gitq . clone "$ORIGIN" "$PROJ"; mkdir -p "$PROJ/.claude/worktrees"
gitq "$PROJ" worktree add "$PROJ/.claude/worktrees/clo-7" -b kaseypurvor/clo-7-x origin/main
TOOL="$LAB/tool"; gitq . clone "$ORIGIN" "$TOOL"   # on main, NO .claude/worktrees

edit() { printf '{"tool_name":"%s","cwd":"%s","tool_input":{"file_path":"%s"}}' "$1" "$2" "$3"; }
bashc() { printf '{"tool_name":"Bash","cwd":"%s","tool_input":{"command":"%s"}}' "$1" "$2"; }

# A. edit a file in the main clone (on main, opts in) -> BLOCK
run_wg "$(edit Edit "$PROJ" "$PROJ/AGENTS.md")"
expect "edit in main clone (.claude/worktrees) -> block" 2 "$RC" "$ERR"
# A2. the block tells the agent how to name its worktree, with a ticket and without one
OUT="$ERR"
has "block message gives the worktree command for a ticket" "git worktree add .claude/worktrees/<ticket-id> -b <user>/<ticket-id>-<slug> origin/main"
has "block message gives the worktree command for work with no ticket" "git worktree add .claude/worktrees/<slug> -b <user>/<slug> origin/main"

# B. edit a file in a worktree (branch != main) -> ALLOW
run_wg "$(edit Edit "$PROJ/.claude/worktrees/clo-7" "$PROJ/.claude/worktrees/clo-7/AGENTS.md")"
expect "edit in worktree -> allow" 0 "$RC"

# C. edit in a repo on main WITHOUT .claude/worktrees -> ALLOW (repo opts out)
run_wg "$(edit Edit "$TOOL" "$TOOL/orient-gate.sh")"
expect "edit in main repo w/o .claude/worktrees -> allow (opts out)" 0 "$RC"

# D. Write a NEW file in the main clone (target need not exist) -> BLOCK
run_wg "$(edit Write "$PROJ" "$PROJ/new-file.txt")"
expect "Write new file in main clone -> block" 2 "$RC"

# E. git commit in the main clone -> BLOCK
run_wg "$(bashc "$PROJ" 'git commit -m x')"
expect "git commit in main clone -> block" 2 "$RC"

# F. git commit in a worktree -> ALLOW
run_wg "$(bashc "$PROJ/.claude/worktrees/clo-7" 'git commit -m x')"
expect "git commit in worktree -> allow" 0 "$RC"

# G. non-commit bash in the main clone -> ALLOW (not a write)
run_wg "$(bashc "$PROJ" 'git status')"
expect "git status in main clone -> allow (not commit)" 0 "$RC"

# H. Read tool -> ALLOW (write-guard ignores reads)
run_wg "$(edit Read "$PROJ" "$PROJ/AGENTS.md")"
expect "Read tool -> allow (write-guard ignores reads)" 0 "$RC"

# I. bypass env -> ALLOW even editing the main clone
ERR=$(CLAUDE_SKIP_WRITE_GUARD=1 bash "$WG" <<<"$(edit Edit "$PROJ" "$PROJ/AGENTS.md")" 2>&1 >/dev/null); RC=$?
expect "write-guard bypass env -> allow" 0 "$RC"

# J. `cd <worktree> && git commit` from the main-clone cwd -> ALLOW (judge the cd target,
#    not cwd — the harness resets cwd to the main clone before each call)
run_wg "$(bashc "$PROJ" "cd $PROJ/.claude/worktrees/clo-7 && git commit -m x")"
expect "cd <worktree> && commit (cwd=main clone) -> allow" 0 "$RC" "$ERR"

# K. `git -C <worktree> commit` from the main-clone cwd -> ALLOW
run_wg "$(bashc "$PROJ" "git -C $PROJ/.claude/worktrees/clo-7 commit -m x")"
expect "git -C <worktree> commit (cwd=main clone) -> allow" 0 "$RC"

# L. `git -C <main clone> commit` from a worktree cwd -> BLOCK (judge the -C target)
run_wg "$(bashc "$PROJ/.claude/worktrees/clo-7" "git -C $PROJ commit -m x")"
expect "git -C <main clone> commit (cwd=worktree) -> block" 2 "$RC"

echo ""
echo "── context-inject ───────────────────────────────────────"
CTX="$HERE/context-inject.py"

# run_ctx <cwd> -> sets RC, RAW (stdout) and OUT (the injected text; empty if none).
# HB is the handbook topics folder the hook reads; BUDGET overrides the token budget;
# PART ("2/3") asks for one part of the text, as one of several hook commands would.
run_ctx() {
  RAW=$(CLAUDE_CONTEXT_HANDBOOK="${HB:-$LAB/no-handbook}" CLAUDE_CONTEXT_BUDGET="${BUDGET:-}" python3 "$CTX" ${PART:+--part "$PART"} \
    <<<"$(printf '{"hook_event_name":"SessionStart","source":"startup","session_id":"c1","cwd":"%s"}' "$1")" 2>"$LAB/ctx.err"); RC=$?
  OUT=$(python3 -c '
import json, sys
try:
    out = json.load(sys.stdin)["hookSpecificOutput"]
    if out["hookEventName"] == "SessionStart":
        print(out["additionalContext"])
except Exception:
    pass' <<<"$RAW")
}

# 1. a repo with no docs/agents/domain.md -> silent, exit 0
PLAIN="$LAB/plain"; gitq . clone "$ORIGIN" "$PLAIN"
run_ctx "$PLAIN"
expect "repo without the domain document -> exit 0" 0 "$RC" "$(cat "$LAB/ctx.err")"
[ -z "$RAW" ] && { PASS=$((PASS+1)); echo "  ✓ repo without the domain document -> prints nothing"; } || { FAIL=$((FAIL+1)); echo "  ✗ repo without the domain document printed: $RAW"; }

# 2. a repo with the domain document -> the document goes in whole
R="$LAB/ctxrepo"; gitq . clone "$ORIGIN" "$R"; mkdir -p "$R/docs/agents" "$R/docs/adr"
printf '# The context files\n\nRule one of the domain document.\n\n```\n# A title inside a code block\n```\n\n## A section after the code block\n\nRule two, the last line.\n' > "$R/docs/agents/domain.md"
gitq "$R" add -A; gitq "$R" commit -m context
run_ctx "$R"
expect "repo with the domain document -> exit 0" 0 "$RC" "$(cat "$LAB/ctx.err")"
has "domain document goes in whole (first line)" "Rule one of the domain document."
has "domain document goes in whole (last line)" "Rule two, the last line."
has "domain document: its own headings sit beneath the hook's" "### The context files"
# A repo with no ADR is told so. With nothing printed, a session cannot tell "none" from "not shown".
has "ADRs: a folder with none in it is headed" "## docs/adr/"
has "ADRs: a folder with none in it says there are none" "No ADRs yet."
# The same holds for the vocabulary, the rulings and the pitfalls: a repo with none is told so.
has "vocabulary: a repo with no term is headed" "## CONTEXT.md"
has "vocabulary: a repo with no term is told so" "No terms yet."
has "rulings: a repo with none is headed" "## docs/rulings.md"
has "rulings: a repo with none is told so" "No rulings in force."
has "pitfalls: a repo with none is headed" "## docs/pitfalls.md"
has "pitfalls: a repo with none is told so" "No pitfalls at present."
# The domain document shows the shape of an ADR in a code block, and that shape starts with a `# ` heading.
grep -qxF -- "# A title inside a code block" <<<"$OUT" && { PASS=$((PASS+1)); echo "  ✓ domain document: a heading inside a code block is shown as written"; } || { FAIL=$((FAIL+1)); echo "  ✗ domain document: a heading inside a code block was changed"; }
grep -qxF -- "#### A section after the code block" <<<"$OUT" && { PASS=$((PASS+1)); echo "  ✓ domain document: a heading after a code block is lowered again"; } || { FAIL=$((FAIL+1)); echo "  ✗ domain document: a heading after a code block was not lowered"; }

# 3. rulings: date, tags and the ruling are kept; the reason and the source are cut;
#    a superseded line is left out
cat > "$R/docs/rulings.md" <<'EOF'
# Rulings

Rulings the human made, one line each.

2026-11-20 · [api, build] · Node runs the TypeScript directly · why: one fewer moving part · from: ORG-4 · superseded by: —
2026-11-21 · Untagged ruling stays in · why: reason-two · from: chat · superseded by: —
2026-11-22 · Old ruling nobody follows · why: reason-three · from: chat · superseded by: 2026-11-23
EOF
run_ctx "$R"
has   "rulings: the file is headed by its name" "## docs/rulings.md"
has   "rulings: date, tags and ruling kept" "2026-11-20 · [api, build] · Node runs the TypeScript directly"
has   "rulings: a line with no tags is kept" "2026-11-21 · Untagged ruling stays in"
lacks "rulings: the reason is cut" "one fewer moving part"
lacks "rulings: the source is cut" "ORG-4"
lacks "rulings: a superseded line is left out" "Old ruling nobody follows"
lacks "rulings: the file's own intro is left out" "Rulings the human made, one line each."
lacks "rulings: once there is one in force, nothing says there are none" "No rulings in force."

# 3b. the rulings file was docs/decisions.md until November 2026, and a repo set up before
#     then still has it under that name: it is read too, so no repo loses its rulings
OLD="$LAB/ctxold"; gitq . clone "$ORIGIN" "$OLD"; mkdir -p "$OLD/docs/agents"
printf '# The context files\n\nThe domain document of an older repo.\n' > "$OLD/docs/agents/domain.md"
printf '# Decisions\n\n2026-11-19 · [api] · A ruling kept under the old name · why: old-name-reason · from: chat · superseded by: —\n' > "$OLD/docs/decisions.md"
run_ctx "$OLD"
has   "the old name: docs/decisions.md is read" "2026-11-19 · [api] · A ruling kept under the old name"
has   "the old name: the file is headed by the name it has" "## docs/decisions.md"
lacks "the old name: its reason is cut like any other" "old-name-reason"
lacks "the old name: a file that is not there is not headed" "## docs/rulings.md"
has   "ADRs: a repo with no ADR folder is told there are none, the same" "No ADRs yet."
printf '# Rulings\n\n2026-11-25 · [api] · A ruling kept under the new name · why: new-name-reason · from: chat · superseded by: —\n' > "$OLD/docs/rulings.md"
run_ctx "$OLD"
has   "both names: docs/rulings.md is read" "2026-11-25 · [api] · A ruling kept under the new name"
has   "both names: docs/decisions.md is read too, so nothing is lost" "2026-11-19 · [api] · A ruling kept under the old name"

# 3c. rulings that are all superseded; an empty file under the old name; and a repo with several
#     vocabularies, which has a CONTEXT-MAP.md at its root and may have no CONTEXT.md there
SUP="$LAB/ctxsup"; gitq . clone "$ORIGIN" "$SUP"; mkdir -p "$SUP/docs/agents"
printf '# The context files\n\nThe domain document.\n' > "$SUP/docs/agents/domain.md"
printf '# Rulings\n\n2026-11-22 · Old ruling nobody follows · why: r · from: chat · superseded by: 2026-11-23\n' > "$SUP/docs/rulings.md"
run_ctx "$SUP"
has   "rulings: a file whose every ruling is superseded says none is in force" "No rulings in force."
lacks "rulings: the superseded ruling is still left out" "Old ruling nobody follows"
rm "$SUP/docs/rulings.md"; printf '# Decisions\n' > "$SUP/docs/decisions.md"
run_ctx "$SUP"
has   "rulings: an empty file under the old name is headed by the name it has" "## docs/decisions.md"
lacks "rulings: and the new name, which is not there, is not headed" "## docs/rulings.md"
printf '# Context map\n\n- ordering: src/ordering/CONTEXT.md\n' > "$SUP/CONTEXT-MAP.md"
run_ctx "$SUP"
has   "vocabulary: a repo with a map of vocabularies is pointed at the map" "CONTEXT-MAP.md says where each one is"
lacks "vocabulary: a repo with a map is not told it has no terms" "No terms yet."

# 4. pitfalls: the symptom and the fix are kept; the count and the source are cut; detail
#    beneath a line is cut; a line the hook cannot read as an entry goes in whole
cat > "$R/docs/pitfalls.md" <<'EOF'
# Pitfalls

Traps in this repo, one line each. The shape:

```
YYYY-MM-DD · <symptom> → <fix> · seen: N · source: <shape-example>
```

## Hooks

2026-11-18 · [hooks] · The commit hook is stale → run the install first · seen: 2 · source: measured-it
  Indented detail · that only the file holds.

## Empty area

Nothing yet.

## Database

18 Nov · a malformed line · seen: 1 · source: kept-whole
EOF
run_ctx "$R"
has   "pitfalls: symptom and fix kept" "2026-11-18 · [hooks] · The commit hook is stale → run the install first"
lacks "pitfalls: the source is cut" "measured-it"
lacks "pitfalls: detail beneath a line is cut" "that only the file holds."
has   "pitfalls: a line it cannot read as an entry goes in whole" "18 Nov · a malformed line · seen: 1 · source: kept-whole"
lacks "pitfalls: the shape example in a code block is left out" "shape-example"
has   "pitfalls: a section heading with entries is kept" "Hooks"
lacks "pitfalls: a section heading with no entries is left out" "Empty area"
lacks "pitfalls: prose under an empty heading is left out" "Nothing yet."
lacks "pitfalls: once there is one, nothing says there are none" "No pitfalls at present."

# 5. the vocabulary: each term, the first sentence of its meaning, and the words to avoid
cat > "$R/CONTEXT.md" <<'EOF'
# Context

The vocabulary of this product.

## Language

**Customer**:
A business that uses the product. Its data is kept apart from every other.
_Avoid_: Tenant, client

**Scenario**:
One alternative structure
being modelled. Second sentence about scenarios.
EOF
run_ctx "$R"
has   "vocabulary: term, first sentence and words to avoid" "Customer: A business that uses the product. Avoid: Tenant, client"
lacks "vocabulary: later sentences are cut" "kept apart from every other"
has   "vocabulary: a first sentence that wraps is joined" "Scenario: One alternative structure being modelled."
lacks "vocabulary: later sentences of a wrapped meaning are cut" "Second sentence about scenarios."
lacks "vocabulary: once there is a term, nothing says there are none" "No terms yet."

# 6. ADRs: the file name and the title only
printf '# Use PostgreSQL for everything\n\nThe ruling, with its long reason.\n' > "$R/docs/adr/0001-use-postgres.md"
printf 'Some front matter line\n\n# Sessions are cookies\n\nOptions turned down.\n' > "$R/docs/adr/0002-session-cookie.md"
run_ctx "$R"
has   "ADRs: file name and title" "0001-use-postgres.md · Use PostgreSQL for everything"
has   "ADRs: the title is found below other lines" "0002-session-cookie.md · Sessions are cookies"
lacks "ADRs: the body is left out" "The ruling, with its long reason."
lacks "ADRs: once there is one, nothing says there are none" "No ADRs yet."

# 7. the handbook's shared pitfalls: entry lines trimmed like a repo's; an anti-pattern
#    written as a heading with prose goes in as its name only
HB="$LAB/handbook"; mkdir -p "$HB"
cat > "$HB/pitfalls.md" <<'EOF'
# Pitfalls

Intro prose of the topic.

## When Writing Tests

### The Teardown That Failed
Long prose, teardown-prose-body.
**Instead:** do the other thing.

## Machines

2026-11-13 · `sudo` asks for a password → hand over one command · seen: 1 · source: measured-shared
EOF
run_ctx "$R"
has   "handbook: an anti-pattern goes in by name" "The Teardown That Failed"
has   "handbook: its section heading is kept" "When Writing Tests"
lacks "handbook: an anti-pattern's prose is left out" "teardown-prose-body"
has   "handbook: an entry line is trimmed like a repo's" '2026-11-13 · `sudo` asks for a password → hand over one command'
lacks "handbook: an entry line's source is cut" "measured-shared"
has   "handbook: the file's path is given" "$HB/pitfalls.md"

# 8. over the budget: the largest file gives way to its tags with counts and its path;
#    the other files still go in line by line
for i in $(seq 1 40); do echo "2026-11-24 · [api] · Bulk ruling number $i of forty · why: padding · from: chat · superseded by: —"; done >> "$R/docs/rulings.md"
BUDGET=600 run_ctx "$R"
lacks "over budget: the largest file's lines are left out" "Bulk ruling number 17 of forty"
has   "over budget: its tags are listed with counts" "api (41), build (1)"
has   "over budget: untagged lines are counted" "1 with no tag"
has   "over budget: it says to search the file by tag" "search docs/rulings.md for a tag"
has   "over budget: a smaller file still goes in line by line" "The commit hook is stale → run the install first"
has   "over budget: the alert names the configured limit" "600-token budget"
has   "over budget: the main agent is told to notify the user" "Tell the user"
BUDGET=1 run_ctx "$R"
lacks "far over budget: even the domain document gives way" "Rule one of the domain document."
has   "far over budget: the domain document's path is still given" "docs/agents/domain.md"
has   "far over budget: the vocabulary gives way to its terms" "Customer, Scenario"
run_ctx "$R"
has   "default budget: forty short lines fit" "Bulk ruling number 17 of forty"
lacks "within budget: no budget alert" "Context budget exceeded"

# 9. it says which commit the files were read at, since `main` may be pulled a moment later
run_ctx "$R"
has "names the hook that read the files" "read by a session-start hook"
has "says this stands in for reading the files first" "do not read them again"
has "names the commit the files were read at" "commit $(git -C "$R" rev-parse --short HEAD)"

# 10. started from a folder inside the repo -> still finds the repo's files
run_ctx "$R/docs/adr"
has "started in a subfolder: finds the repo's files" "Rule one of the domain document."

# 11. the hook's input is not JSON -> falls back to the folder it runs in, exit 0
RAW=$(cd "$R" && CLAUDE_CONTEXT_HANDBOOK="$HB" python3 "$CTX" <<<'not json' 2>"$LAB/ctx.err"); RC=$?
expect "input that is not JSON -> exit 0" 0 "$RC" "$(cat "$LAB/ctx.err")"
grep -qF "Rule one of the domain document." <<<"$RAW" && { PASS=$((PASS+1)); echo "  ✓ input that is not JSON -> uses the folder it runs in"; } || { FAIL=$((FAIL+1)); echo "  ✗ input that is not JSON -> printed: $RAW"; }

# 12. Claude Code shows only a 2 KB preview of a hook's text once it passes about 10,000
#     characters, so the hook never prints more than that, whatever the budget says
for i in $(seq 1 300); do echo "2026-11-24 · [db] · Bulk trap number $i of three hundred → its fix · seen: 1 · source: measured"; done >> "$R/docs/pitfalls.md"
run_ctx "$R"
[ "${#OUT}" -le 10000 ] && { PASS=$((PASS+1)); echo "  ✓ a large repo: the text stays within what a hook can deliver (${#OUT} characters)"; } || { FAIL=$((FAIL+1)); echo "  ✗ a large repo: the text is ${#OUT} characters, over what a hook can deliver"; }
has "a large repo: the file that would not fit gives way to its tags" "db (300)"
has "a large repo: the files that fit still go in line by line" "Bulk ruling number 17 of forty"
lacks "too few registered parts alone do not report a token-budget breach" "Context budget exceeded"

# 13. the text is split into parts, one for each hook command, because each command gets
#     its own 10,000 characters: nothing is lost and no part is over the limit
ALL=""; BIG=0
for n in 1 2 3; do
  PART="$n/3" run_ctx "$R"; ALL="$ALL$OUT"$'\n'; [ "${#OUT}" -gt "$BIG" ] && BIG=${#OUT}
  [ "$n" = 2 ] && has "three parts: a later part says which part it is" "part 2 of 3"
  [ "$n" = 2 ] && has "three parts: a file cut in two is headed again" "## docs/pitfalls.md (continued)"
  [ "$n" = 2 ] && has "three parts: so is the section the cut fell in" "Database: (continued)"
done
[ "$BIG" -le 10000 ] && [ "$BIG" -gt 0 ] && { PASS=$((PASS+1)); echo "  ✓ three parts: none is over what a hook can deliver (largest $BIG characters)"; } || { FAIL=$((FAIL+1)); echo "  ✗ three parts: the largest is $BIG characters"; }
TRAPS=$(grep -c "Bulk trap number" <<<"$ALL")
[ "$TRAPS" = 300 ] && { PASS=$((PASS+1)); echo "  ✓ three parts: all 300 lines of the large file arrive, each once"; } || { FAIL=$((FAIL+1)); echo "  ✗ three parts: $TRAPS of the 300 lines arrived"; }
OUT="$ALL"
has "three parts: the first file is still there" "Rule one of the domain document."
has "three parts: the last file is still there" "hand over one command"

# 14. fewer parts than the text needs -> the largest file gives way, as with one part
ALL=""; for n in 1 2; do PART="$n/2" run_ctx "$R"; ALL="$ALL$OUT"$'\n'; done; OUT="$ALL"
has   "two parts: the file that would not fit gives way to its tags" "db (300)"
has   "two parts: the other files go in line by line" "Bulk ruling number 17 of forty"

# 15. a part the text does not need prints nothing
PART="4/4" run_ctx "$R"
expect "a part that is not needed -> exit 0" 0 "$RC" "$(cat "$LAB/ctx.err")"
[ -z "$RAW" ] && { PASS=$((PASS+1)); echo "  ✓ a part that is not needed -> prints nothing"; } || { FAIL=$((FAIL+1)); echo "  ✗ a part that is not needed printed ${#RAW} characters"; }

# run_sub <cwd> <agent type> [session id] -> like run_ctx, for the hook as it runs when a
# subagent starts. OUT is filled only when the text is printed under that event's own name.
# CONFIG stands in for the folder Claude Code keeps each session's team file under, and LEAD
# for the process id of the Claude Code that runs the hook (no team is led by process 0).
CONFIG="$LAB/config"
run_sub() {
  RAW=$(CLAUDE_CONFIG_DIR="$CONFIG" CLAUDE_PID="${LEAD:-0}" CLAUDE_CONTEXT_HANDBOOK="${HB:-$LAB/no-handbook}" CLAUDE_CONTEXT_BUDGET="${BUDGET:-}" python3 "$CTX" ${PART:+--part "$PART"} \
    <<<"$(printf '{"hook_event_name":"SubagentStart","session_id":"%s","agent_id":"a1","agent_type":"%s","cwd":"%s"}' "${3:-abcd1234-0000-4000-8000-000000000000}" "$2" "$1")" 2>"$LAB/ctx.err"); RC=$?
  OUT=$(python3 -c '
import json, sys
try:
    out = json.load(sys.stdin)["hookSpecificOutput"]
    if out["hookEventName"] == "SubagentStart":
        print(out["additionalContext"])
except Exception:
    pass' <<<"$RAW")
}
# silent <name>: the hook printed nothing at all.
silent() { if [ -z "$RAW" ]; then PASS=$((PASS+1)); echo "  ✓ $1"; else FAIL=$((FAIL+1)); echo "  ✗ $1 — printed ${#RAW} characters"; fi; }

BUDGET_REPO="$LAB/budget-repo"
mkdir -p "$BUDGET_REPO/docs/agents"
printf 'Budget test repo.' > "$BUDGET_REPO/docs/agents/domain.md"
# Fill a one-part packet to exactly 1,000 estimated tokens. The XML envelope is
# added after the budget check; the hook counts the text between its two lines.
HB="$LAB/no-handbook" run_ctx "$BUDGET_REPO"
packet=${OUT#*$'\n'}
packet=${packet%$'\n'*}
printf '%*s' "$((3500 - ${#packet}))" '' | tr ' ' '.' >> "$BUDGET_REPO/docs/agents/domain.md"
HB="$LAB/no-handbook" BUDGET=1000 run_ctx "$BUDGET_REPO"
has   "exactly at the budget: the full domain text is delivered" "Budget test repo."
lacks "exactly at the budget: no alert" "Context budget exceeded"
printf . >> "$BUDGET_REPO/docs/agents/domain.md"
HB="$LAB/no-handbook" BUDGET=1000 run_ctx "$BUDGET_REPO"
has   "one character over the budget: the agent is alerted" "1,000-token budget"

# Each fixture headline is 100 characters including its newline. The first set fits
# just under the default budget with room for headings. The second exceeds it.
echo 'Budget test repo.' > "$BUDGET_REPO/docs/agents/domain.md"
python3 - <<'PY' > "$LAB/budget-rulings"
for number in range(1, 2851):
    print(f"2026-12-02 · [testing] · Budget test ruling {number:04d}".ljust(99, "."))
PY
head -n 2750 "$LAB/budget-rulings" > "$BUDGET_REPO/docs/rulings.md"
PART=1/32 run_ctx "$BUDGET_REPO"
has   "near 80,000 tokens: the default keeps the headlines" "Budget test ruling 0001"
lacks "near 80,000 tokens: no overflow alert" "Context budget exceeded"
tail -n 100 "$LAB/budget-rulings" >> "$BUDGET_REPO/docs/rulings.md"
PART=1/32 run_ctx "$BUDGET_REPO"
has   "above 80,000 tokens: the default budget raises an alert" "80,000-token budget"
has   "above 80,000 tokens: the existing tag fallback is delivered" "testing (2850)"
PART=1/32 run_sub "$BUDGET_REPO" ticket-reviewer
has   "above budget: the reviewer must relay the alert to the parent agent" "parent agent"

# 16. when a subagent starts: a builder, a ticket reviewer and a frontend verifier are given
#     the text, under that event's own name; a bug hunter and any other kind of agent nothing
SUB="$LAB/subrepo"; gitq . clone "$ORIGIN" "$SUB"; mkdir -p "$SUB/docs/agents"
printf '# The context files\n\nThe one rule of the subagent test.\n' > "$SUB/docs/agents/domain.md"
gitq "$SUB" add -A; gitq "$SUB" commit -m context
run_sub "$SUB" builder
expect "subagent start, a builder -> exit 0" 0 "$RC" "$(cat "$LAB/ctx.err")"
has "subagent start: a builder is given the text, under the event's own name" "The one rule of the subagent test."
has "subagent start: the text names the hook that read the files" "read by a subagent-start hook"
# A subagent may be sent to work in another repo than the one the session is in, so the text
# says which repo it was read in. The main agent's text does not need to.
has "subagent start: the text names the folder of the repo it was read in" "The context files of the repo at $SUB, read by"
has "subagent start: the text says what to do if the work is in another repo" "If your work is in another repo, set these aside and read that repo's own, as your instructions say to do when this text is not there."
has "subagent start: the text still says it stands in for reading the files" "do not read them again in full"
# The session may sit in a worktree, and a builder may be sent to another worktree of the same
# repo. So the folder named is the repo's main folder, which every worktree is a worktree of.
gitq "$SUB" worktree add "$LAB/subrepo-worktree" -b side
run_sub "$LAB/subrepo-worktree" builder
has "subagent start, the session in a worktree: the text names the repo's main folder" "The context files of the repo at $SUB, read by"
has "subagent start, the session in a worktree: the files are read in that worktree" "on branch side"
run_ctx "$SUB"
lacks "session start: the text does not name the folder" "The context files of the repo at"
RAW=$(CLAUDE_CONFIG_DIR="$CONFIG" CLAUDE_CONTEXT_HANDBOOK="$LAB/no-handbook" python3 "$CTX" \
  <<<"$(printf '{"hook_event_name":"SessionStart","source":"startup","session_id":"c1","agent_type":"general-purpose","cwd":"%s"}' "$SUB")" 2>"$LAB/ctx.err")
grep -qF "The one rule of the subagent test." <<<"$RAW" && { PASS=$((PASS+1)); echo "  ✓ session start: a session that runs as an agent of any type is still given the text"; } || { FAIL=$((FAIL+1)); echo "  ✗ session start: a session that runs as an agent was given nothing"; }
run_sub "$SUB" ticket-reviewer
has "subagent start: a ticket reviewer is given the text" "The one rule of the subagent test."
run_sub "$SUB" frontend-verifier
has "subagent start: a frontend verifier is given the text" "The one rule of the subagent test."
# The bug hunter reads only the code of a change, so it is given nothing.
run_sub "$SUB" bug-hunter
expect "subagent start, a bug hunter -> exit 0" 0 "$RC" "$(cat "$LAB/ctx.err")"
silent "subagent start: a bug hunter is given nothing"
# The ticket reviewer's type was `code-reviewer` until 30 November 2026. A session that started
# before then may still send one, so the old name is still given the text.
run_sub "$SUB" code-reviewer
has "subagent start: the ticket reviewer under its old type, code-reviewer, is still given the text" "The one rule of the subagent test."
run_sub "$SUB" general-purpose
expect "subagent start, a research agent -> exit 0" 0 "$RC" "$(cat "$LAB/ctx.err")"
silent "subagent start: a research agent is given nothing"
run_sub "$SUB" Explore
silent "subagent start: an Explore agent is given nothing"
run_sub "$SUB" ""
silent "subagent start: an agent with no type is given nothing"

# 17. a subagent spawned with a name runs as a teammate, and Claude Code then gives the hook
#     the name in place of the type. The session's team file lists each name with its type
mkdir -p "$CONFIG/teams/session-abcd1234"
cat > "$CONFIG/teams/session-abcd1234/config.json" <<'EOF'
{"name": "session-abcd1234", "members": [
  {"name": "team-lead", "agentType": "team-lead"},
  {"name": "wren", "agentType": "builder"},
  {"name": "owl", "agentType": "ticket-reviewer"},
  {"name": "ibis", "agentType": "frontend-verifier"},
  {"name": "shrike", "agentType": "bug-hunter"},
  {"name": "rook", "agentType": "code-reviewer"},
  {"name": "lark", "agentType": "general-purpose"},
  {"name": "finch"}
]}
EOF
run_sub "$SUB" wren
has "a named builder is given the text" "The one rule of the subagent test."
run_sub "$SUB" owl
has "a named ticket reviewer is given the text" "The one rule of the subagent test."
run_sub "$SUB" ibis
has "a named frontend verifier is given the text" "The one rule of the subagent test."
run_sub "$SUB" shrike
silent "a named bug hunter is given nothing"
run_sub "$SUB" rook
has "a named reviewer of the old type, code-reviewer, is given the text" "The one rule of the subagent test."
run_sub "$SUB" lark
silent "a named research agent is given nothing"
run_sub "$SUB" finch
silent "a named agent the team file gives no type for is given nothing"
run_sub "$SUB" robin
silent "a name that is not in the team file is given nothing"
# a name can be taken again by a newer agent, and the newest entry of a name is the one meant
mkdir -p "$CONFIG/teams/session-d0b1e001" "$CONFIG/teams/session-d0b1e002"
echo '{"members": [{"name": "wren", "agentType": "general-purpose"}, {"name": "wren", "agentType": "builder"}]}' > "$CONFIG/teams/session-d0b1e001/config.json"
echo '{"members": [{"name": "wren", "agentType": "builder"}, {"name": "wren", "agentType": "general-purpose"}]}' > "$CONFIG/teams/session-d0b1e002/config.json"
run_sub "$SUB" wren "d0b1e001-0000-4000-8000-000000000000"
has "a name used twice, a builder the newer: given the text" "The one rule of the subagent test."
run_sub "$SUB" wren "d0b1e002-0000-4000-8000-000000000000"
silent "a name used twice, a research agent the newer: given nothing"
# with no CLAUDE_CONFIG_DIR set, the config folder is ~/.claude
mkdir -p "$LAB/home/.claude/teams/session-abcd1234"; cp "$CONFIG/teams/session-abcd1234/config.json" "$LAB/home/.claude/teams/session-abcd1234/"
RAW=$(env -u CLAUDE_CONFIG_DIR HOME="$LAB/home" CLAUDE_CONTEXT_HANDBOOK="$LAB/no-handbook" python3 "$CTX" \
  <<<"$(printf '{"hook_event_name":"SubagentStart","session_id":"abcd1234-0000-4000-8000-000000000000","agent_id":"a1","agent_type":"wren","cwd":"%s"}' "$SUB")" 2>"$LAB/ctx.err")
grep -qF "The one rule of the subagent test." <<<"$RAW" && { PASS=$((PASS+1)); echo "  ✓ no config folder set: the team file is looked for under ~/.claude"; } || { FAIL=$((FAIL+1)); echo "  ✗ no config folder set: a named builder was given nothing"; }

# 18. the team file is Claude Code's own and its layout may change. When the type cannot be
#     found, the hook prints nothing and still exits 0
run_sub "$SUB" wren "ffff0000-0000-4000-8000-000000000000"
expect "a named agent, no team file for the session -> exit 0" 0 "$RC" "$(cat "$LAB/ctx.err")"
silent "a named agent, no team file for the session -> given nothing"
mkdir -p "$CONFIG/teams/session-bad00000"; echo 'not json' > "$CONFIG/teams/session-bad00000/config.json"
run_sub "$SUB" wren "bad00000-0000-4000-8000-000000000000"
expect "a team file that is not JSON -> exit 0" 0 "$RC" "$(cat "$LAB/ctx.err")"
silent "a team file that is not JSON -> given nothing"
# three other shapes: a list at the top, no list of members, a member that is not an object
N=0
for shape in '[{"name": "wren", "agentType": "builder"}]' '{"name": "session-0dd0000"}' '{"members": ["wren"]}'; do
  N=$((N+1)); mkdir -p "$CONFIG/teams/session-0dd0000$N"; echo "$shape" > "$CONFIG/teams/session-0dd0000$N/config.json"
  run_sub "$SUB" wren "0dd0000$N-0000-4000-8000-000000000000"
  expect "a team file of another shape ($N of 3) -> exit 0" 0 "$RC" "$(cat "$LAB/ctx.err")"
  silent "a team file of another shape ($N of 3) -> given nothing"
done

# 18b. after /clear a session has a new id, and Claude Code keeps the team's folder under the
#      id the process started with. So when no folder carries the id the hook is given, the
#      team is the one led by the Claude Code process that runs the hook. The search passes
#      over the folders made above: other sessions' teams, broken files, and an empty folder.
#      NOBODY is a process id no process can have, so its start time cannot be read; the
#      hook then goes by the id alone.
NOBODY=999999999
mkdir -p "$CONFIG/teams/session-f1d00000" "$CONFIG/teams/session-e0000000"
cat > "$CONFIG/teams/session-f1d00000/config.json" <<EOF
{"name": "session-f1d00000", "leadSessionId": "f1d00000-0000-4000-8000-000000000000",
 "leadProcess": {"pid": $NOBODY, "procStart": "1"},
 "members": [{"name": "team-lead", "agentType": "team-lead"}, {"name": "kite", "agentType": "builder"}, {"name": "swift", "agentType": "general-purpose"}]}
EOF
CLEARED="c1ea0000-0000-4000-8000-000000000000"
LEAD=$NOBODY run_sub "$SUB" kite "$CLEARED"
expect "after a clear, a named builder -> exit 0" 0 "$RC" "$(cat "$LAB/ctx.err")"
has "after a clear: a named builder is found by the process that leads its team, and given the text" "The one rule of the subagent test."
LEAD=$NOBODY run_sub "$SUB" swift "$CLEARED"
silent "after a clear: a named research agent is still given nothing"
LEAD=999999998 run_sub "$SUB" kite "$CLEARED"
expect "after a clear, no team led by this process -> exit 0" 0 "$RC" "$(cat "$LAB/ctx.err")"
silent "after a clear: with no team led by this process, a named agent is given nothing"
RAW=$(env -u CLAUDE_PID CLAUDE_CONFIG_DIR="$CONFIG" CLAUDE_CONTEXT_HANDBOOK="$LAB/no-handbook" python3 "$CTX" \
  <<<"$(printf '{"hook_event_name":"SubagentStart","session_id":"%s","agent_id":"a1","agent_type":"kite","cwd":"%s"}' "$CLEARED" "$SUB")" 2>"$LAB/ctx.err"); RC=$?
expect "after a clear, the process id is not known -> exit 0" 0 "$RC" "$(cat "$LAB/ctx.err")"
silent "after a clear: with the process id not known, a named agent is given nothing"

# 18c. a session that is killed leaves its team folder behind, and a later process can be
#      given the same id. Two teams then record one process id. The live one is the one whose
#      recorded start time is the start time of the process that runs the hook. Here that
#      process is this test's own shell, so the start time is a real one, read from /proc.
ME=$$; STARTED=$(python3 -c 'import sys; s = open(f"/proc/{sys.argv[1]}/stat").read(); print(s[s.rindex(")") + 2:].split()[19])' "$ME")
team() { # <folder> <process id> <start time> <the type of the member named heron>
  mkdir -p "$CONFIG/teams/$1"
  printf '{"leadProcess": {"pid": %s, "procStart": "%s"}, "members": [{"name": "heron", "agentType": "%s"}]}\n' "$2" "$3" "$4" > "$CONFIG/teams/$1/config.json"
}
team session-a0000001 "$ME" 1 general-purpose        # left behind by a dead process; sorts first
team session-f2000000 "$ME" "$STARTED" builder       # the live one
LEAD=$ME run_sub "$SUB" heron "$CLEARED"
has "two teams with one process id: the one started when this process started is used (a builder)" "The one rule of the subagent test."
team session-a0000001 "$ME" 1 builder
team session-f2000000 "$ME" "$STARTED" general-purpose
LEAD=$ME run_sub "$SUB" heron "$CLEARED"
silent "two teams with one process id: the one left behind is not used (a research agent)"
rm -rf "$CONFIG/teams/session-a0000001" "$CONFIG/teams/session-f2000000"
# where the start time cannot be read, one team with the process id is taken, and two are not
team session-a0000002 "$NOBODY" 1 builder
LEAD=$NOBODY run_sub "$SUB" heron "$CLEARED"
expect "two teams with one process id, its start time not known -> exit 0" 0 "$RC" "$(cat "$LAB/ctx.err")"
silent "two teams with one process id, its start time not known: neither is used"
rm -rf "$CONFIG/teams/session-a0000002"
# the session's own folder comes first: a team that only shares the process id is not looked at
team session-a0000003 "$ME" "$STARTED" general-purpose
mkdir -p "$CONFIG/teams/session-0e000000"; echo '{"members": [{"name": "heron", "agentType": "builder"}]}' > "$CONFIG/teams/session-0e000000/config.json"
LEAD=$ME run_sub "$SUB" heron "0e000000-0000-4000-8000-000000000000"
has "the session's own team folder is used before any found by process id" "The one rule of the subagent test."
rm -rf "$CONFIG/teams/session-a0000003"

# 19. a subagent is given what the main agent is given: every line of it, in the same order.
#     Only the opening line differs, and where the parts are cut, since that line is longer.
#     Check the same number of parts that are registered for both events.
# lines <text>: the text without its opening line, the lines that wrap and head each part, and blank lines
lines() { grep -v -E "^</?repo-context|^Continued: part [0-9]+ of [0-9]+ |\(continued\)\$|^This repo's context files, read by |^The context files of the repo at |^\$" <<<"$1"; }
TEXT_MAIN=""; for n in $(seq 1 32); do PART="$n/32" run_ctx "$R"; TEXT_MAIN="$TEXT_MAIN$OUT"$'\n'; done
TEXT_SUB=""
for n in $(seq 1 32); do
  PART="$n/32" run_sub "$R" builder; TEXT_SUB="$TEXT_SUB$OUT"$'\n'
  [ "$n" = 2 ] && has "subagent start, in parts: a later part says which part it is" "part 2 of 3"
done
[ "$(lines "$TEXT_MAIN" | wc -l)" -gt 300 ] && [ "$(lines "$TEXT_SUB")" = "$(lines "$TEXT_MAIN")" ] \
  && { PASS=$((PASS+1)); echo "  ✓ subagent start: every line the main agent is given, in the same order ($(lines "$TEXT_SUB" | wc -l) lines)"; } \
  || { FAIL=$((FAIL+1)); echo "  ✗ subagent start: the lines are not the main agent's ($(lines "$TEXT_SUB" | wc -l) against $(lines "$TEXT_MAIN" | wc -l))"; }

# (end context-inject)

echo ""
echo "════════════════════════════════════════════════════════"
echo "PASS=$PASS  FAIL=$FAIL"
[ "$FAIL" -eq 0 ] || exit 1
