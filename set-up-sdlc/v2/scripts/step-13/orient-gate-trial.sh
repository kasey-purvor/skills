#!/usr/bin/env bash
# Does the orient gate block a reviewer whose branch is behind main? (DEV-26, step 12.) Test tooling.
#
# Usage: bash orient-gate-trial.sh <path to orient-gate.sh>
#
# It builds a throwaway repo with its own origin, one worktree on a branch, and a main that has
# moved on by one commit. Then it feeds the gate the same JSON Claude Code would, for a reader in
# each of two folders, and prints what the gate answered and whether any checkout moved.
# Nothing outside the throwaway folder is touched: the gate's markers go to a TMPDIR inside it.
set -uo pipefail
GATE="$1"
LAB="$(mktemp -d "${TMPDIR:-/tmp}/orient-trial.XXXXXX")"
export TMPDIR="$LAB/tmp"; mkdir -p "$TMPDIR"
g() { git -c user.name=trial -c user.email=trial@example.invalid -c init.defaultBranch=main "$@"; }

g init -q --bare "$LAB/origin.git"
g clone -q "$LAB/origin.git" "$LAB/repo" 2>/dev/null
cd "$LAB/repo" || exit 1
g checkout -q -b main 2>/dev/null
echo one > file.txt; g add file.txt; g commit -q -m "first"; g push -q -u origin main
mkdir -p .claude/worktrees
g worktree add -q .claude/worktrees/org-1 -b kasey-thecloudassist/org-1-change origin/main
WT="$LAB/repo/.claude/worktrees/org-1"

# main moves on by one commit, from another clone, as when another pull request merges
g clone -q "$LAB/origin.git" "$LAB/other"
( cd "$LAB/other" && echo two >> file.txt && g commit -q -am "second, merged by someone else" && g push -q origin main )

ask() { # <label> <session> <cwd> <tool> <input json>
  local label="$1" session="$2" cwd="$3" tool="$4" input="$5" out code
  out="$(printf '{"tool_name":"%s","cwd":"%s","session_id":"%s","tool_input":%s}' "$tool" "$cwd" "$session" "$input" | bash "$GATE" 2>&1)"
  code=$?
  echo "--- $label"
  echo "    gate: $([ "$code" = 2 ] && echo BLOCKED || echo "allowed (exit $code)")"
  [ -n "$out" ] && echo "$out" | sed 's/^/    | /' | cut -c1-230
  echo "    worktree at $(git -C "$WT" rev-parse --short HEAD), main folder at $(git -C "$LAB/repo" rev-parse --short HEAD), origin/main at $(git -C "$LAB/repo" rev-parse --short origin/main 2>/dev/null)"
}

echo "start: worktree at $(git -C "$WT" rev-parse --short HEAD), main folder at $(git -C "$LAB/repo" rev-parse --short HEAD); origin has one commit more"
ask "1. a reader whose folder is the worktree, Read tool" s1 "$WT" Read "{\"file_path\":\"$WT/file.txt\"}"
ask "2. the same reader, a shell command that reads a file" s2 "$WT" Bash '{"command":"cat file.txt"}'
ask "3. a reader whose folder is the main folder, Read of the worktree's file by full path" s3 "$LAB/repo" Read "{\"file_path\":\"$WT/file.txt\"}"
ask "4. a reader in the main folder, a shell command that opens with cd into the worktree" s4 "$LAB/repo" Bash "{\"command\":\"cd $WT && cat file.txt\"}"
echo "--- 5. what the gate's message asks for, done in the worktree: git merge origin/main"
before="$(git -C "$WT" rev-parse --short HEAD)"
g -C "$WT" merge -q origin/main
echo "    worktree moved from $before to $(git -C "$WT" rev-parse --short HEAD)"
ask "6. the reader in the worktree again, after that merge" s1 "$WT" Read "{\"file_path\":\"$WT/file.txt\"}"
echo "--- 7. main moves on again, by one more commit, while that reader is at work"
( cd "$LAB/other" && echo three >> file.txt && g commit -q -am "third, merged by someone else" && g push -q origin main )
ask "8. the same reader, already at work in the worktree, reads again" s1 "$WT" Read "{\"file_path\":\"$WT/file.txt\"}"
ask "9. an agent of another session makes its first read in that worktree" s9 "$WT" Read "{\"file_path\":\"$WT/file.txt\"}"
rm -rf "$LAB"
