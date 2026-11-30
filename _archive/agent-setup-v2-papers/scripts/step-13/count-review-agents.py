"""How reviewers and verifiers have been sent in Org Assist (DEV-45). Reads only; prints counts.

Usage: python3 -I count-review-agents.py [<since, as YYYY-MM-DD>]

It reads the record of every subagent of every Org Assist session in this profile, sorts each
by the job its first message gives it (a review against the ticket, a bug hunt, a frontend
check, a build), and counts the agent type it was sent as and the model it ran on. No prompt
text is printed.
"""
import collections
import glob
import json
import os
import sys

since = sys.argv[1] if len(sys.argv) > 1 else "2026-11-01"
config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
folders = glob.glob(os.path.join(config, "projects", "-home-kasey-dev-wsl-Cloud-assist-Org-assist*"))
JOBS = [
    ("frontend check", ("verify-frontend-change",)),
    ("bug hunt", ("bug-hunt.md",)),
    ("review against the ticket", ("against-ticket.md",)),
]
rows = collections.Counter()
seen = 0
for folder in folders:
    for meta_path in glob.glob(os.path.join(folder, "*", "subagents", "*.meta.json")):
        record = meta_path.replace(".meta.json", ".jsonl")
        if not os.path.exists(record):
            continue
        try:
            meta = json.load(open(meta_path, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        kind = meta.get("agentType") or "?"
        first, models, when = "", collections.Counter(), ""
        try:
            for raw in open(record, encoding="utf-8", errors="replace"):
                try:
                    entry = json.loads(raw)
                except ValueError:
                    continue
                when = when or (entry.get("timestamp") or "")[:10]
                message = entry.get("message") or {}
                if not first and entry.get("type") == "user":
                    content = message.get("content")
                    first = content if isinstance(content, str) else " ".join(
                        part.get("text", "") for part in content or [] if isinstance(part, dict))
                if entry.get("type") == "assistant" and message.get("model"):
                    models[message["model"]] += 1
        except OSError:
            continue
        if when < since:
            continue
        seen += 1
        job = next((name for name, words in JOBS if any(word in first for word in words)), None)
        if job is None and kind == "builder":
            job = "build"
        if job is None:
            continue
        model = models.most_common(1)[0][0] if models else "?"
        defined = kind in ("builder", "code-reviewer")
        rows[(job, kind if defined else "a type with no definition of ours, or a name", model)] += 1
print(f"subagent records read since {since}: {seen}")
for (job, kind, model), n in sorted(rows.items()):
    print(f"  {n:3}  {job:27} sent as: {kind:46} ran on: {model}")
