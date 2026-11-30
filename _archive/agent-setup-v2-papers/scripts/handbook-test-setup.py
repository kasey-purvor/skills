# Set up six scratch folders for the handbook test: one copy of the builder's
# instructions each (today's, or one of two changed versions) and an empty helper library.
import pathlib, re

base = pathlib.Path("hb").resolve()
src = pathlib.Path("/home/kasey/.claude/agents/builder.md").read_text()
body = re.split(r"^---\s*$", src, maxsplit=2, flags=re.M)[2].lstrip("\n")

LINE_1 = "- Your brief points; the ticket specifies. The brief names your tickets, your worktree and branch, the order to build in, where to stop, and what the human has authorised (committing, pushing). What to build comes from each ticket: read its description and its comments (`get_issue` and `list_comments`).\n"
LINE_2_PLAIN = "- Read the handbook chapters on each ticket's `Standards:` line, each in full, before you write code. If the work touches a subject they do not cover, or a ticket has no such line, use the handbook's router to find the chapter, read it too, and say so in your report.\n"
LINE_2_STRICT = "- Before you write any code or any test, read every handbook chapter on each ticket's `Standards:` line, and any your brief names. The chapter files are in the `dev-standards-handbook` skill's `topics/` folder, one file for each name. Read each file whole, from its first line to its last: a search, a skim or a partial read does not count, and neither does what you remember of it. These chapters are the standards your work is reviewed against, so work built without them is sent back. If the work touches a subject they do not cover, or a ticket has no such line, use the handbook's router to find the chapter and read that too. In your report, list each chapter file you read whole, and for each one name a rule from it that shaped what you built.\n"
LINE_3 = "- Where there is no ticket, the brief is the specification.\n"

def changed(line_2):
    t = body
    a = "The brief comes from the agent that sent you (the orchestrator): it names the worktree, the branch, the tickets, the build order and any gates. Follow it exactly."
    b = " Your brief names the handbook chapters to read, each by file: read every one in full before you write code. If the work turns out to touch a subject the brief did not name, use the `dev-standards-handbook` skill's router to find that chapter and read it too."
    c = "- Read every ticket with both `get_issue` and `list_comments`. Comments carry decisions the description does not.\n"
    for old in (a, b, c):
        assert t.count(old) == 1, old[:50]
    t = t.replace(a, "The brief comes from the agent that sent you (the orchestrator). Follow it exactly.")
    t = t.replace(b, "")
    t = t.replace(c, LINE_1 + line_2 + LINE_3)
    return t

versions = {"today": body, "ticket": changed(LINE_2_PLAIN), "strict": changed(LINE_2_STRICT)}
runs = {"q3": "today", "m7": "today", "d2": "ticket", "x5": "ticket", "h8": "strict", "t4": "strict"}

agents_md = """# Agent instructions

A small Python library of HTTP client helpers. It uses the standard library only: add no dependencies.

- Code lives in `httputil/`, one module for each helper. Tests live in `tests/`, named `test_<module>.py`.
- The full local check is `python3 -m unittest discover -s tests -v`, run from this folder.
- This folder is not under version control. Do not initialise git here.
- There are no other context files here: no `CONTEXT.md` and no `docs/` folder.
"""
for run, version in runs.items():
    lib = base / run / "httputil-lib"
    (lib / "httputil").mkdir(parents=True, exist_ok=True)
    (lib / "tests").mkdir(parents=True, exist_ok=True)
    (lib / "httputil" / "__init__.py").write_text("")
    (lib / "tests" / "__init__.py").write_text("")
    (lib / "AGENTS.md").write_text(agents_md)
    (base / run / "definition.md").write_text(versions[version])
    print(run, version, len(versions[version].split()), "words")
print(base)
