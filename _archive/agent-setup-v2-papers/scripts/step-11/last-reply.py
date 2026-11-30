"""Print what a test session said since the owner's last message (step 11, DEV-27). Test tooling.

Usage: python3 -I last-reply.py <the folder the session was started in>

It reads the newest record for that folder and prints the session's text since the last
message a person typed, a one-line count of the tool calls in between, and any questions
it has put in a form (each with its options). Nothing is changed.
"""
import json
import os
import pathlib
import sys

config = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR", str(pathlib.Path.home() / ".claude")))
folder = config / "projects" / sys.argv[1].replace("/", "-").replace("_", "-").replace(".", "-")
records = sorted(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
if not records:
    sys.exit(f"no record in {folder}")

entries = []
for raw in records[-1].read_text(encoding="utf-8").split("\n"):
    if raw.strip():
        try:
            entries.append(json.loads(raw))
        except json.JSONDecodeError:
            pass


def typed(entry):
    """True for a message a person typed: not a tool result, not a note the harness added."""
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("isSidechain"):
        return False
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        return not content.startswith("<")
    return any(p.get("type") == "text" and not p.get("text", "").startswith("<") for p in content or []) and not any(
        p.get("type") == "tool_result" for p in content or [])


start = max((i for i, e in enumerate(entries) if typed(e)), default=0)
tools = {}
for entry in entries[start + 1:]:
    if entry.get("type") != "assistant" or entry.get("isSidechain"):
        continue
    for part in (entry.get("message") or {}).get("content") or []:
        if part.get("type") == "text" and part.get("text", "").strip():
            print(part["text"].rstrip() + "\n")
        elif part.get("type") == "tool_use":
            name = part["name"].split("__")[-1]
            tools[name] = tools.get(name, 0) + 1
            if part["name"] == "AskUserQuestion":
                for q in part["input"].get("questions", []):
                    print(f"FORM [{q.get('header')}] {q.get('question')}")
                    for n, o in enumerate(q.get("options", []), 1):
                        print(f"   {n}. {o.get('label')}: {o.get('description', '')}")
                    print()
print("(tool calls since the owner's last message: " + (", ".join(f"{k} {v}" for k, v in sorted(tools.items())) or "none") + ")")
