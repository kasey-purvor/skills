# Run the wrap-up reader on every session in one folder, as it is and with the agent's
# replies whole, and print the sizes side by side. Writes extracts to OUT.
import contextlib, glob, importlib.util, io, os, sys

SCRIPT = "/home/kasey/.claude/skills/session-wrap-up/scripts/extract-session.py"
FOLDER = "/home/kasey/.claude-work/projects/-home-kasey-dev-wsl-Cloud-assist-Org-assist/"
OUT = os.path.dirname(os.path.abspath(__file__)) + "/out"
os.makedirs(OUT, exist_ok=True)


def load():
    spec = importlib.util.spec_from_file_location("extract_session", SCRIPT)
    ex = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ex)
    return ex


def run(ex, path, out):
    sys.argv = ["extract-session.py", "--file", path, "--out", out]
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        ex.main()
    return os.path.getsize(out)


rows = []
for path in sorted(glob.glob(FOLDER + "*.jsonl")):
    sid = os.path.basename(path)[:8]
    ex = load()
    cut = run(ex, path, f"{OUT}/{sid}.cut.md")
    turns, meta = ex.parse_claude(path)
    ex2 = load()
    ex2.ASSIST_MAX = 10**9
    whole = run(ex2, path, f"{OUT}/{sid}.whole.md")
    wturns, _ = ex2.parse_claude(path)
    blocks = [t for r, t, _ in wturns if r == "CLAUDE"]
    over = [len(t) for t in blocks if len(t) > 900]
    humans = ex.human_count(turns)
    # sizes in characters of the file (bytes for non-ASCII; use chars)
    cut_c = len(open(f"{OUT}/{sid}.cut.md").read())
    whole_c = len(open(f"{OUT}/{sid}.whole.md").read())
    rows.append((sid, humans, len(blocks), len(over), cut_c, whole_c))

print(f"{'session':9} {'human':>5} {'blocks':>6} {'>900':>5} {'cut chars':>10} {'whole chars':>11} "
      f"{'cut tok':>8} {'whole tok':>9} {'+tok':>7} {'cut%1M':>6} {'whl%1M':>6} {'cut%200k':>8} {'whl%200k':>8}")
for sid, h, b, o, c, w in rows:
    ct, wt = int(c / 3.5), int(w / 3.5)
    print(f"{sid:9} {h:5} {b:6} {o:5} {c:10,} {w:11,} {ct:8,} {wt:9,} {wt-ct:7,} "
          f"{ct/1e4:6.1f} {wt/1e4:6.1f} {ct/2e3:8.1f} {wt/2e3:8.1f}")
tc = sum(r[4] for r in rows); tw = sum(r[5] for r in rows)
print(f"total chars cut {tc:,} whole {tw:,}; tokens {int(tc/3.5):,} -> {int(tw/3.5):,}")
