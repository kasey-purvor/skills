#!/usr/bin/env bash
# Personal SessionStart hook — injects the vendored `superpower-using-superpowers`
# skill as session context, replicating the superpowers plugin's own SessionStart
# injection after that plugin was disabled.
#
# Trimmed vs. the plugin original: Claude Code on Linux only, so no Windows
# polyglot wrapper and no legacy `~/.config/superpowers/skills` migration warning.
set -euo pipefail

skill_file="${HOME}/.claude/skills/superpower-using-superpowers/SKILL.md"
content="$(cat "$skill_file" 2>/dev/null || echo "Error reading superpower-using-superpowers skill")"

# JSON-escape via bash parameter substitution (one single-pass each — fast).
escape_for_json() {
    local s="$1"
    s="${s//\\/\\\\}"
    s="${s//\"/\\\"}"
    s="${s//$'\n'/\\n}"
    s="${s//$'\r'/\\r}"
    s="${s//$'\t'/\\t}"
    printf '%s' "$s"
}

escaped="$(escape_for_json "$content")"
session_context="<EXTREMELY_IMPORTANT>\nYou have superpowers.\n\n**Below is the full content of your 'superpower-using-superpowers' skill - your introduction to using skills. For all other skills, use the 'Skill' tool:**\n\n${escaped}\n</EXTREMELY_IMPORTANT>"

# Claude Code consumes hookSpecificOutput.additionalContext (nested form).
printf '{\n  "hookSpecificOutput": {\n    "hookEventName": "SessionStart",\n    "additionalContext": "%s"\n  }\n}\n' "$session_context"
exit 0
