# Write this session's dialogue only: everything Kasey typed and everything the agent
# said to him, both in full and in order. No tool calls, tool output or subagent reports.
# It reuses the wrap-up skill's own reader to tell the human's words from everything else.
import importlib.util, pathlib, sys, collections

spec = importlib.util.spec_from_file_location("extract_session", "/home/kasey/.claude/skills/session-wrap-up/scripts/extract-session.py")
ex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex)
ex.ASSIST_MAX = 10**9

transcript = "/home/kasey/.claude-work/projects/-home-kasey-dev-wsl-Cloud-assist-Org-assist/1f4a8e38-6764-4e44-ae05-045211472719.jsonl"
turns, meta = ex.parse_claude(transcript)
roles = collections.Counter(r for r, _, _ in turns)

out = ["# The dialogue of one session, in order",
       "",
       "Everything Kasey typed (USER) and everything the agent said to him (CLAUDE), in full.",
       "Tool calls, tool output and subagents' reports are left out; a line in square brackets marks where one was.",
       "A MARKER line is where the session's context was compacted: the agent lost its earlier memory there and worked from a summary.",
       ""]
skipped = 0
for role, text, ts in turns:
    if role.startswith("USER") or role == "CLAUDE":
        if skipped:
            out.append(f"[{skipped} tool calls or messages from other agents left out]\n"); skipped = 0
        out.append(f"**{role}** {ex.stamp(ts)}\n{text.strip()}\n")
    elif role == "MARKER":
        if skipped:
            out.append(f"[{skipped} tool calls or messages from other agents left out]\n"); skipped = 0
        out.append(f"**MARKER** {ex.stamp(ts)} {text.strip()[:200]}\n")
    else:
        skipped += 1
body = "\n".join(out)
pathlib.Path("dialogue.md").write_text(body)
human = [t for r, t, _ in turns if r.startswith("USER")]
claude = [t for r, t, _ in turns if r == "CLAUDE"]
print("turn kinds:", dict(roles))
print(f"human turns {len(human)}, {sum(len(t.split()) for t in human)} words; agent turns {len(claude)}, {sum(len(t.split()) for t in claude)} words")
print(f"dialogue.md: {len(body)} characters, about {int(len(body) / 3.5):,} tokens")
