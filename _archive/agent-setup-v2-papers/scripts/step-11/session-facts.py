"""The facts a test run is judged on, read from a session's own record (step 11, DEV-27). Test tooling.

Usage: python3 -I session-facts.py <a session's .jsonl record> [<a word or pattern that would name another repo>]

Prints: how many calls of each tool; every path named in a tool call, grouped by its first
folders; any call that names another repo; and, in time order, the owner's messages, every
file written or edited, every write to Linear, and the git and session commands that matter.
Nothing is changed.
"""
import collections
import json
import re
import sys

record = sys.argv[1]
other = sys.argv[2] if len(sys.argv) > 2 else r"Org_assist|dev_wsl|Cloud_assist"
COMMANDS = re.compile(
    r"claude\s+(-p|--print|--model)|git\s+worktree\s+add|git\s+(-C\s+\S+\s+)?push|git\s+commit|git\s+merge|"
    r"core\.hooksPath|git\s+rm|rm\s+(-f\s+)?CLAUDE")
paths, tools, hits, events = collections.Counter(), collections.Counter(), [], []
n = 0
for raw in open(record, encoding="utf-8"):
    if not raw.strip():
        continue
    try:
        entry = json.loads(raw)
    except json.JSONDecodeError:
        continue
    n += 1
    when = (entry.get("timestamp") or "")[11:19]
    content = (entry.get("message") or {}).get("content")
    if entry.get("type") == "user" and isinstance(content, str) and not content.startswith("<"):
        events.append(f"[{n}] {when} OWNER: {content[:100]}")
    if not isinstance(content, list):
        continue
    for part in content:
        if part.get("type") == "text" and entry.get("type") == "user" and not part["text"].startswith("<"):
            events.append(f"[{n}] {when} OWNER: {part['text'][:100]}")
        if part.get("type") != "tool_use":
            continue
        name = part["name"].split("__")[-1]
        tools[name] += 1
        given = part.get("input") or {}
        text = json.dumps(given, ensure_ascii=False)
        for found in re.findall(r"(?:~|/home/kasey|/tmp|/mnt)/[A-Za-z0-9_.\-/~]+", text):
            found = re.sub(r"/tmp/claude-1000/[^/]+/[^/]+/scratchpad", "<its scratchpad>", found)
            paths["/".join(found.split("/")[:6])] += 1
        if re.search(other, text, re.I):
            hits.append(f"[{n}] {name}: {text[:260]}")
        if name in ("Write", "Edit"):
            events.append(f"[{n}] {when} {name}: {given.get('file_path')}")
        elif name in ("save_issue", "save_comment", "save_project", "save_document"):
            events.append(f"[{n}] {when} LINEAR {name}: {text[:240]}")
        elif name == "AskUserQuestion":
            events.append(f"[{n}] {when} FORM: " + " | ".join(q.get("header", "") for q in given.get("questions", [])))
        elif name == "Agent":
            events.append(f"[{n}] {when} AGENT: " + json.dumps({k: v for k, v in given.items() if k != "prompt"}))
        elif name == "Bash" and COMMANDS.search(given.get("command", "")):
            events.append(f"[{n}] {when} Bash: " + given.get("command", "").replace("\n", " ⏎ ")[:340])

print("tool calls:", dict(tools))
print("\npaths named in tool calls, by their first folders:")
for key, count in sorted(paths.items()):
    print(f"  {count:4}  {key}")
print("\ncalls that name another repo:")
print("\n".join("  " + h for h in hits) or "  (none)")
print("\nin time order: the owner's messages, files written, writes to Linear, forms, agents sent, and git and session commands:")
print("\n".join("  " + e for e in events))
