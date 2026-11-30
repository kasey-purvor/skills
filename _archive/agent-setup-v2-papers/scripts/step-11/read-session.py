"""Print what a Claude Code session said and did, from its record (step 11, DEV-27). Test tooling.

Usage: python3 -I read-session.py <project folder name or a .jsonl file> [--from N] [--text-only] [--full]

  <project folder name>   the folder the session was started in, such as /tmp/dev-27-setup-tests/new-repo:
                          the newest record for that folder is read
  --from N                start at the N-th entry of the record (entries are numbered in the output)
  --text-only             leave out the tool calls and their results
  --full                  do not shorten tool inputs and results

Each entry is printed with its number, its time and who it is from. Nothing is changed.
"""
import json
import os
import pathlib
import sys

args = sys.argv[1:]
start = int(args[args.index("--from") + 1]) if "--from" in args else 0
text_only = "--text-only" in args
full = "--full" in args
target = args[0]

if target.endswith(".jsonl"):
    record = pathlib.Path(target)
else:
    config = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR", str(pathlib.Path.home() / ".claude")))
    folder = config / "projects" / target.replace("/", "-").replace("_", "-").replace(".", "-")
    records = sorted(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    if not records:
        sys.exit(f"no record in {folder}")
    record = records[-1]
print(f"# {record}")


def short(text, limit):
    text = text if isinstance(text, str) else json.dumps(text, ensure_ascii=False)
    return text if full or len(text) <= limit else text[:limit] + f" …[{len(text) - limit} more]"


n = 0
for raw in record.read_text(encoding="utf-8").split("\n"):
    if not raw.strip():
        continue
    try:
        entry = json.loads(raw)
    except json.JSONDecodeError:
        continue
    n += 1
    if n < start:
        continue
    kind = entry.get("type")
    when = (entry.get("timestamp") or "")[11:19]
    side = " (subagent)" if entry.get("isSidechain") else ""
    message = entry.get("message") or {}
    content = message.get("content")
    if kind not in ("user", "assistant"):
        continue
    if isinstance(content, str):
        print(f"\n[{n}] {when} {kind.upper()}{side}:\n{short(content, 6000)}")
        continue
    for part in content or []:
        t = part.get("type")
        if t == "text":
            print(f"\n[{n}] {when} {kind.upper()}{side}:\n{short(part.get('text', ''), 12000)}")
        elif t == "tool_use" and not text_only:
            print(f"\n[{n}] {when} TOOL {part.get('name')}{side}: {short(part.get('input'), 700)}")
        elif t == "tool_result" and not text_only:
            body = part.get("content")
            if isinstance(body, list):
                body = "\n".join(p.get("text", "") for p in body if isinstance(p, dict))
            print(f"[{n}] {when} RESULT{' (error)' if part.get('is_error') else ''}: {short(body or '', 500)}")
print(f"\n# {n} entries")
