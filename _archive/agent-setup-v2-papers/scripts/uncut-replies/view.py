import importlib.util, sys, re, glob, json
sys.path.insert(0, ".")
spec = importlib.util.spec_from_file_location("x", "/home/kasey/.claude/skills/session-wrap-up/scripts/extract-session.py")
ex = importlib.util.module_from_spec(spec); spec.loader.exec_module(ex); ex.ASSIST_MAX = 10**9
F = "/home/kasey/.claude-work/projects/-home-kasey-dev-wsl-Cloud-assist-Org-assist/"
sid, stamps = sys.argv[1], sys.argv[2:]
path = glob.glob(F + sid + "*.jsonl")[0]
turns, _ = ex.parse_claude(path)
users = [i for i, (r, _, _) in enumerate(turns) if r.startswith("USER")]
for k, i in enumerate(users):
    if ex.stamp(turns[i][2]) not in stamps: continue
    print(f"=== {sid} {ex.stamp(turns[i][2])} HUMAN: {ex.oneline(turns[i][1])[:330]!r}")
    lo = users[k-1] if k else -1
    for j in range(lo+1, i):
        if turns[j][0] == "CLAUDE":
            b = turns[j][1]
            print(f"  --- block len {len(b)} | starts: {ex.oneline(b)[:90]!r}")
            off = 0
            for line in b.split("\n"):
                if re.match(r"^\s*(?:[-*]\s+)?(?:#+\s*)?(?:\*\*)?(?:Q|Option |Job |Question |\| ?)?(\d{1,2}|[A-H])[\.\):,| ]", line):
                    print(f"     {off:5} {line[:75]!r}")
                off += len(line) + 1
