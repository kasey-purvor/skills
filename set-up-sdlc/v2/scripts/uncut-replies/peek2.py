import importlib.util, sys, re, glob
spec = importlib.util.spec_from_file_location("x", "/home/kasey/.claude/skills/session-wrap-up/scripts/extract-session.py")
ex = importlib.util.module_from_spec(spec); spec.loader.exec_module(ex); ex.ASSIST_MAX = 10**9
F = "/home/kasey/.claude-work/projects/-home-kasey-dev-wsl-Cloud-assist-Org-assist/"
sid, stamps = sys.argv[1], sys.argv[2:]
path = glob.glob(F + sid + "*.jsonl")[0]
turns, _ = ex.parse_claude(path)
prev = -1
LISTY = re.compile(r"^\s*(?:[-*]\s+)?(?:#+\s*)?(?:\*\*)?(?:Q|Option|Job|Question|Step|\()?\s*(\d{1,2}|[A-H])\b|^\s*\|\s*\**\d|option|recommend", re.I)
for i, (r, t, ts) in enumerate(turns):
    if r.startswith("USER"):
        if ex.stamp(ts) in stamps:
            print(f"=== {ex.stamp(ts)} HUMAN: {ex.oneline(t)[:160]!r}")
            for j in range(prev + 1, i):
                if turns[j][0] == "CLAUDE":
                    b = turns[j][1]
                    print(f"--- block len {len(b)}")
                    off = 0
                    for line in b.split("\n"):
                        if line.strip() and LISTY.search(line):
                            print(f"  {off:5} {line[:70]!r}")
                        off += len(line) + 1
        prev = i
