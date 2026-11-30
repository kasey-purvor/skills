# Read the six test builders' records. For each: which handbook chapters it opened,
# whether whole, whether before its first code, what its report says, and how long it took.
import json, pathlib, re, datetime

root = pathlib.Path("/home/kasey/.claude-work/projects/-home-kasey-dev-wsl-Cloud-assist-Org-assist/1f4a8e38-6764-4e44-ae05-045211472719")
base = pathlib.Path("hb").resolve()
runs = {"q3": "today's wording, brief names nothing", "m7": "today's wording, brief names them",
        "d2": "from the ticket", "x5": "from the ticket",
        "h8": "ticket + brief, strict", "t4": "ticket + brief, strict"}
topics = pathlib.Path("/home/kasey/.claude/skills/dev-standards-handbook/topics")
size = {p.stem: len(p.read_text().splitlines()) for p in topics.glob("*.md")}

for run, label in runs.items():
    path = next((p for p in sorted(root.rglob("*.jsonl")) if f"/hb/{run}/definition.md" in p.read_text()[:6000]), None)
    if not path:
        print(run, "no record"); continue
    seen = set(); step = 0; first_code = None; reads = {}; skills = []; texts = []; stamps = []; out_tokens = 0; usage_seen = set()
    for raw in path.read_text().splitlines():
        try: rec = json.loads(raw)
        except ValueError: continue
        if rec.get("timestamp"): stamps.append(rec["timestamp"])
        msg = rec.get("message") or {}
        if msg.get("id") and msg["id"] not in usage_seen and msg.get("usage"):
            usage_seen.add(msg["id"]); out_tokens += msg["usage"].get("output_tokens", 0)
        content = msg.get("content")
        if not isinstance(content, list): continue
        for part in content:
            if part.get("type") == "text" and msg.get("role") == "assistant":
                texts.append(part.get("text", ""))
            if part.get("type") != "tool_use" or part.get("id") in seen: continue
            seen.add(part["id"]); step += 1
            name, inp = part.get("name", ""), part.get("input") or {}
            if name == "Skill": skills.append(inp.get("skill"))
            if name == "SendMessage": texts.append(str(inp.get("message", "")))
            target = inp.get("file_path", "")
            if name in ("Write", "Edit") and f"/hb/{run}/httputil-lib/" in target and target.endswith(".py") and "__init__" not in target:
                first_code = first_code or step
            if name == "Read":
                m = re.search(r"dev-standards-handbook/topics/([a-z-]+)\.md", target)
                if m:
                    whole = "offset" not in inp and "limit" not in inp
                    reads.setdefault(m.group(1), []).append((step, "whole" if whole else f"part (from line {inp.get('offset', 1)}, {inp.get('limit', 'to end')} lines)"))
            elif name == "Bash":
                for m in re.finditer(r"dev-standards-handbook/topics/([a-z-]+)\.md", str(inp.get("command", ""))):
                    reads.setdefault(m.group(1), []).append((step, "shell: " + str(inp.get("command", "")).split()[0]))
    report = max(texts, key=len) if texts else ""
    t0 = datetime.datetime.fromisoformat(stamps[0].replace("Z", "+00:00")); t1 = datetime.datetime.fromisoformat(stamps[-1].replace("Z", "+00:00"))
    print(f"\n== {run}: {label}")
    print(f"   steps {step}; first code at step {first_code}; took {int((t1 - t0).total_seconds() // 60)} min {int((t1 - t0).total_seconds() % 60)} s; output tokens {out_tokens}")
    for ch in ("error-handling", "testing"):
        rs = reads.get(ch, [])
        whole_before = any(kind == "whole" and (first_code is None or s < first_code) for s, kind in rs)
        print(f"   {ch}: read whole before code: {whole_before}  ({'; '.join(f'step {s} {k}' for s, k in rs) or 'never opened'})")
    others = {ch: rs for ch, rs in reads.items() if ch not in ("error-handling", "testing")}
    for ch, rs in others.items():
        print(f"   also {ch} ({size.get(ch)} lines): " + "; ".join(f"step {s} {k}" for s, k in rs))
    print("   skills it loaded itself:", skills)
    print("   report:", len(report.split()), "words | names error-handling:", "error-handling" in report, "| names testing chapter:", bool(re.search(r"testing(\.md)?", report)),
          "| gives a rule from each chapter:", bool(re.search(r"[Rr]ules? (that|from)[^\n]{0,40}shaped", report)))
    cap = [m.group(0) for py in (base / run / "httputil-lib" / "httputil").glob("*.py") for m in re.finditer(r"MAX\w* *= *[0-9.]+", py.read_text())]
    print("   cap in the code:", cap)
