#!/usr/bin/env bash
# A fresh interactive Claude Code session on a tmux server of its own, for step 11's test runs (DEV-27).
# Kasey's own tmux server is never touched: every command here goes to the server named dev27.
#
# Usage:
#   test-session.sh start <repo folder> <log folder>   start `claude --model opus` in the repo
#   test-session.sh shell <folder>                     start a plain shell instead (to try this script)
#   test-session.sh say <file>                         paste the file's text as one message, and send it
#   test-session.sh key <tmux keys...>                 send keys: Enter, Down, Escape, a slash command ...
#   test-session.sh shot [lines]                       print the end of the screen (60 lines by default)
#   test-session.sh all                                print everything the pane still holds
#   test-session.sh wait <minutes>                     wait until the session stops working, or asks something
#   test-session.sh stop                               end the server
#
# The session is started without the variables Claude Code sets for the session this script is run
# from, so that what starts is a session of its own, as one opened in a new terminal. It keeps the
# profile (CLAUDE_CONFIG_DIR, GH_CONFIG_DIR, CLOUD_PROFILE), so it is signed in as this terminal is.
# Set CLAUDE_HOOK_DEBUG_LOG to a file when calling `start`, and the session's guard hooks write
# what they decided to it. Left unset, they write nothing.
#
# `wait` reads the screen into a variable before it searches it. Searched through a pipe under
# pipefail, a line that is already there can be reported as missing.
set -uo pipefail
NAME=dev27
PANE=test
BUSY='esc to interrupt'                              # on the screen while the session is working
ASKING='Do you want to|\(y/n\)|❯ 1\. |1\. Yes|usage limit|limit reached|trust this folder'

tm() { tmux -L "$NAME" "$@"; }
# The screen with the blank lines at its foot left off: a pane is 150 rows tall whatever it holds.
screen() {
  tm capture-pane -p -S -"${1:-60}" -t "$PANE" 2>/dev/null | sed -e 's/[[:space:]]*$//' |
    awk '{ line[NR] = $0 } /[^[:space:]]/ { last = NR } END { for (i = 1; i <= last; i++) print line[i] }'
}

start_server() { # <folder> <command...>
  local folder="$1"; shift
  local unset_args=() name
  while IFS= read -r name; do
    case "$name" in CLAUDE_CONFIG_DIR|CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS) ;; *) unset_args+=(-u "$name") ;; esac
  done < <(env | sed -n 's/^\(CLAUDE[A-Z_0-9]*\)=.*/\1/p')
  tm kill-server 2>/dev/null
  env "${unset_args[@]}" -u TMUX -u TMUX_PANE TERM=xterm-256color \
    tmux -L "$NAME" -f /dev/null new-session -d -s "$PANE" -x 200 -y 150 -c "$folder" "$@"
  tm set-option -t "$PANE" history-limit 50000 >/dev/null 2>&1
}

case "${1:-}" in
  start)
    repo="$2"; logs="$3"; mkdir -p "$logs"
    cat > "$logs/run.sh" <<RUN
#!/usr/bin/env bash
cd "$repo" || exit 1
export CLAUDE_CONFIG_DIR="${CLAUDE_CONFIG_DIR:-}" GH_CONFIG_DIR="${GH_CONFIG_DIR:-}" CLOUD_PROFILE="${CLOUD_PROFILE:-}"
export CLAUDE_HOOK_DEBUG_LOG="${CLAUDE_HOOK_DEBUG_LOG:-}"
exec claude --model opus --debug-file "$logs/debug.txt"
RUN
    start_server "$repo" bash -c "bash '$logs/run.sh'; echo \"[claude exited with \$?]\"; exec bash --norc"
    echo "started in $repo; the log folder is $logs"
    ;;
  shell) start_server "$2" bash --norc; echo "a plain shell is started in $2" ;;
  say)
    tm load-buffer -b message "$2" && tm paste-buffer -p -d -b message -t "$PANE"
    sleep 1.5
    tm send-keys -t "$PANE" Enter
    ;;
  key) shift; tm send-keys -t "$PANE" "$@" ;;
  shot) screen "${2:-60}" | tail -"${2:-60}" ;;
  all) tm capture-pane -p -S - -t "$PANE" | sed -e 's/[[:space:]]*$//' ;;
  wait)
    limit=$(( ${2:-10} * 60 )); waited=0; last=""; quiet=0
    sleep 3
    while [ "$waited" -lt "$limit" ]; do
      text="$(screen 30)"
      tail_text="$(tail -12 <<<"$text")"
      if grep -q -E "$ASKING" <<<"$tail_text"; then echo "ASKING after about ${waited}s"; exit 0; fi
      if grep -q -- "$BUSY" <<<"$text"; then quiet=0
      elif [ "$text" = "$last" ]; then quiet=$((quiet+1)); [ "$quiet" -ge 2 ] && { echo "IDLE after about ${waited}s"; exit 0; }
      else quiet=0; fi
      last="$text"; sleep 5; waited=$((waited+5))
    done
    echo "STILL WORKING after ${2:-10} minutes"; exit 1
    ;;
  stop) tm kill-server 2>/dev/null; echo "the test tmux server is stopped" ;;
  *) sed -n '2,18p' "$0"; exit 2 ;;
esac
