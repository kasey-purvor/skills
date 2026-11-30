"""Check a repo that has been set up against the setup skill's demo. It reports, and changes nothing.

Usage: python3 -I check-setup.py <the repo's folder>
       python3 -I check-setup.py <a skill folder> <the repo's folder>      against another copy of the skill

Run it at the end of a setup, and again whenever you want to know where a repo has moved away
from the demo. It checks the repo against the skill's own list, "What must exist at the end",
bar the hooks, which belong to the machine and not to the repo. Then it compares each section
of the repo's AGENTS.md that the demo marks "keep" with the demo's text:

  keep as written                   the section's text must be the demo's, word for word
  keep, with this repo's values     the same, with anything at all where the demo has {{...}}
  the six house rules something     reported as DIFF when a row is not the demo's, word for word.
  else leans on                     House rules are the repo's own, so this is never a fault by
                                    itself: the change must trace to the owner's yes
  a kept paragraph or line          must be there word for word

A section that is the repo's own is only reported as there or not there.

Each line it prints starts with a mark:

  ok     as the demo has it
  note   something of the repo's own, for information
  DIFF   a kept text is not the demo's. That is not always a fault: the skill lets a kept text
         give way on the owner's yes. Show the owner each one, and trace it to that yes
  FAIL   something a setup must leave behind is missing or wrong

Exit 0 when nothing is marked FAIL or DIFF, 1 otherwise, and 2 when it is given no folder.
Its own test is break-check-setup.py, beside it.
"""
import difflib
import pathlib
import re
import subprocess
import sys

given = sys.argv[1:]
if len(given) == 1 and given[0] not in ("-h", "--help"):
    # the skill is the folder this script sits in: <skill>/scripts/check-setup.py
    skill, repo = pathlib.Path(__file__).resolve().parent.parent, pathlib.Path(given[0])
elif len(given) == 2:
    skill, repo = pathlib.Path(given[0]), pathlib.Path(given[1])
else:
    print(__doc__.strip())
    sys.exit(0 if given[:1] in (["-h"], ["--help"]) else 2)
HEADING = re.compile(r"^(#{1,6}) (.+)$")
RELIED_ON = ["Models", "Reviews", "Fix rounds", "Credit", "Other sessions", "This file"]
STANDARD = ["Naming", "Layout", "Decisions", "Secrets"]
bad = 0


def say(mark, text, detail=None):
    global bad
    if mark in ("FAIL", "DIFF"):
        bad += 1
    print(f"{mark:<5} {text}")
    for line in detail or []:
        print("        " + line[:220])


def strip_notes(text):
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        if lines[i].startswith("> **Setup note"):
            while i < len(lines) and lines[i].startswith(">"):
                i += 1
            i += 1
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def sections(text):
    """heading text -> the lines under it, up to the next heading of any level."""
    found, name, body = {}, None, []
    for line in text.split("\n"):
        m = HEADING.match(line)
        if m:
            if name is not None:
                found[name] = body
            name, body = m.group(2).strip(), []
        elif name is not None:
            body.append(line.rstrip())
    if name is not None:
        found[name] = body
    return {k: "\n".join(v).strip("\n") for k, v in found.items()}


def labels(demo_text):
    """heading text -> the bold opening of its note."""
    found, lines = {}, demo_text.split("\n")
    for n, line in enumerate(lines):
        m = HEADING.match(line)
        if m and n + 2 < len(lines) and lines[n + 2].startswith("> **Setup note"):
            found[m.group(2).strip()] = re.match(r"> \*\*Setup note\.?\s*(.*?)\*\*", lines[n + 2]).group(1).strip()
    return found


def squeeze(text):
    return re.sub(r"\n{3,}", "\n\n", text)


def as_pattern(text):
    parts = re.split(r"\{\{.*?\}\}", text)
    return re.compile("(.+?)".join(re.escape(p) for p in parts), re.S)


def diff(want, got):
    lines = difflib.unified_diff(want.split("\n"), got.split("\n"), "the demo", "the repo", lineterm="", n=0)
    return [l for l in lines if not l.startswith(("---", "+++", "@@"))][:14]


# ---- what must exist at the end --------------------------------------------------------
agents_path = repo / "AGENTS.md"
if not agents_path.is_file():
    say("FAIL", "there is no AGENTS.md at the repo's root")
    sys.exit(1)
agents = agents_path.read_text(encoding="utf-8")
say("ok" if "Setup note" not in agents else "FAIL", "AGENTS.md holds no setup note")
say("ok" if "{{" not in agents and "}}" not in agents else "FAIL", "AGENTS.md holds no double brace")
domain = repo / "docs/agents/domain.md"
say("ok" if domain.is_file() and domain.read_bytes() == (skill / "domain.md").read_bytes() else "FAIL",
    "docs/agents/domain.md is identical to the master copy")
for f in ("CONTEXT.md", "docs/rulings.md", "docs/pitfalls.md"):
    say("ok" if (repo / f).is_file() else "FAIL", f"{f} is there")
for d in ("docs/adr", "docs/PRD"):
    say("ok" if (repo / d).is_dir() else "FAIL", f"the folder {d}/ is there")
ignored = subprocess.run(["git", "-C", str(repo), "check-ignore", "-q", ".claude/worktrees/x"]).returncode == 0
say("ok" if (repo / ".claude/worktrees").is_dir() and ignored else "FAIL", ".claude/worktrees/ is there and git ignores it")

# ---- the sections the demo marks "keep" -------------------------------------------------
demo_raw = (skill / "AGENTS-demo.md").read_text(encoding="utf-8")
label = labels(demo_raw)
demo = sections(strip_notes(demo_raw))
mine = sections(agents)

for name, want in demo.items():
    how = label.get(name, "")
    if name == "Agent instructions":
        continue
    if name not in mine:
        say("FAIL" if how.startswith("Keep") else "note", f"[{name}] the heading is not in the repo's file ({how})")
        continue
    got = mine[name]
    if name == "House rules":
        rows = {m.group(1): line for line in got.split("\n") if (m := re.match(r"\| ([^|]+?) \|", line))}
        demo_rows = {m.group(1): line for line in want.split("\n") if (m := re.match(r"\| ([^|]+?) \|", line))}
        for r in RELIED_ON:
            say("ok" if rows.get(r) == demo_rows[r] else "DIFF", f"[House rules] the {r} row is word for word",
                None if rows.get(r) == demo_rows[r] else diff(demo_rows[r], rows.get(r, "(no such row)")))
        for r in STANDARD:
            state = "word for word" if rows.get(r) == demo_rows[r] else ("changed" if r in rows else "not there")
            say("ok" if state == "word for word" else "note", f"[House rules] the {r} row is {state}")
        extra = [r for r in rows if r not in demo_rows and r.strip("- ")]
        say("note", f"[House rules] rows of the repo's own: {', '.join(extra) if extra else 'none'}")
    elif how == "Keep as written.":
        same = squeeze(got) == squeeze(want)
        say("ok" if same else "DIFF", f"[{name}] kept word for word", None if same else diff(want, got))
    elif how.startswith("Keep, with this repo's values"):
        same = as_pattern(squeeze(want)).fullmatch(squeeze(got)) is not None
        plain = squeeze(want).replace("{{", "").replace("}}", "")
        say("ok" if same else "DIFF", f"[{name}] kept, apart from the repo's own values", None if same else diff(plain, got))
    elif name == "Scheduled runs":
        first = want.split("\n\n")[0]
        say("ok" if first in got else "DIFF", "[Scheduled runs] the first paragraph is word for word",
            None if first in got else diff(first, got.split("\n\n")[0]))
    elif name == "About this repo":
        para = next(p for p in want.split("\n\n") if p.startswith("This table is the whole list."))
        say("ok" if para in got else "DIFF", "[About this repo] the paragraph under the table is word for word")
    elif name == "Where code goes":
        line = "Ask before adding a suffix that is not in this table."
        say("ok" if line in got else "note", f"[Where code goes] the heading is there; the line under the table is {'there' if line in got else 'not there'}")
    else:
        say("note", f"[{name}] the repo's own: the heading is there")

extra_headings = [h for h in mine if h not in demo]
if extra_headings:
    say("note", "headings of the repo's own: " + ", ".join(extra_headings))

# ---- three things the kept sections lean on ---------------------------------------------
say("ok" if len(re.findall(r"full local check", agents, re.I)) >= 2 else "DIFF",
    "the file says what the full local check is, outside the Building table")
say("ok" if re.search(r"[Dd]ocuments are |counts as a document|is a document", agents) else "DIFF",
    "the file says what counts as a document")
print(f"\n{bad} marked FAIL or DIFF")
sys.exit(1 if bad else 0)
