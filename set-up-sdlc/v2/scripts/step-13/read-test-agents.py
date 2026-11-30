"""What each subagent of a test session was given and did, from the session's own records (DEV-45).

Usage: python3 -I read-test-agents.py <the folder the session was started in> [<newer than, HH:MM>]

For every subagent of the newest session started in that folder it prints: the type or name
Claude Code recorded for it, the model it ran on, whether the context hook's text is in its
record outside its own replies, where that text sits, and its tool calls. Reads only.
"""
import collections
import glob
import json
import os
import sys

config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
folder = os.path.join(config, "projects", sys.argv[1].replace("/", "-").replace("_", "-").replace(".", "-"))
after = sys.argv[2] if len(sys.argv) > 2 else ""
sessions = sorted(glob.glob(os.path.join(folder, "*.jsonl")), key=os.path.getmtime)
if not sessions:
    sys.exit(f"no record in {folder}")
session = sessions[-1]
print(f"session record: {os.path.basename(session)}")
MARK = "read by a subagent-start hook"
rows = []
for meta_path in glob.glob(os.path.join(session[:-6], "subagents", "*.meta.json")):
    record = meta_path.replace(".meta.json", ".jsonl")
    try:
        meta = json.load(open(meta_path, encoding="utf-8"))
    except (OSError, ValueError):
        meta = {}
    models, tools, where, started, first_kinds = collections.Counter(), collections.Counter(), set(), "", []
    for raw in open(record, encoding="utf-8", errors="replace"):
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        started = started or (entry.get("timestamp") or "")[11:16]
        kind = entry.get("type")
        if len(first_kinds) < 6:
            first_kinds.append(kind + ("/" + str((entry.get("attachment") or {}).get("type")) if kind == "attachment" else ""))
        message = entry.get("message") or {}
        if kind == "assistant":
            if message.get("model"):
                models[message["model"]] += 1
            for part in message.get("content") or []:
                if isinstance(part, dict) and part.get("type") == "tool_use":
                    tools[part.get("name", "?").split("__")[-1]] += 1
            continue
        if MARK in raw:
            where.add(kind + ("/" + str((entry.get("attachment") or {}).get("type")) if kind == "attachment" else ""))
    if after and started < after:
        continue
    rows.append((started, meta.get("agentType") or "?", os.path.basename(record)[:22], (models.most_common(1) or [("?", 0)])[0][0],
                 "GIVEN the hook's text" if where else "not given it", ",".join(sorted(where)) or "-",
                 ", ".join(f"{k} {v}" for k, v in sorted(tools.items())) or "no tool calls", " > ".join(first_kinds)))
for row in sorted(rows):
    print(f"{row[0]}  {row[1]:24} {row[3]:18} {row[4]:22} in: {row[5]:28} tools: {row[6]}")
    print(f"       record {row[2]}   first entries: {row[7]}")
