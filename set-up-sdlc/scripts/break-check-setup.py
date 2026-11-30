"""Prove that check-setup.py can fail: build a good repo from the skill's files, then break it one way at a time.

Usage: python3 -I break-check-setup.py <check-setup.py> <the skill's folder> <a fresh scratch folder>

This is check-setup.py's own test. Run it after any change to that script, to the demo or to the
domain document. Each break must make the check exit 1 and print the line named for it. Some changes
must NOT fail it: a different value in a slot, and anything in a section that is the repo's own. The good repo is rebuilt before each break. It also
runs the check the way a setup does, with the repo's folder alone, and with no folder at all.
"""
import pathlib
import shutil
import subprocess
import sys

check, skill, scratch = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
if scratch.exists():
    sys.exit(f"{scratch} is already there: give a fresh folder")
repo = scratch / "repo"


def strip_demo(text):
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        if lines[i].startswith("> **Setup note"):
            while i < len(lines) and lines[i].startswith(">"):
                i += 1
            i += 1
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out).replace("{{", "").replace("}}", "")


GOOD = strip_demo((skill / "AGENTS-demo.md").read_text(encoding="utf-8"))


def build():
    if repo.exists():
        shutil.rmtree(repo)
    repo.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    (repo / "AGENTS.md").write_text(GOOD, encoding="utf-8")
    shutil.copytree(skill / "placeholders", repo, dirs_exist_ok=True)
    (repo / "docs/agents").mkdir(parents=True)
    shutil.copyfile(skill / "domain.md", repo / "docs/agents/domain.md")
    (repo / ".claude/worktrees").mkdir(parents=True)
    (repo / ".gitignore").write_text(".claude/worktrees/\n", encoding="utf-8")


def agents(old, new):
    def go():
        t = (repo / "AGENTS.md").read_text(encoding="utf-8")
        assert t.count(old) == 1, f"{old!r} found {t.count(old)} times"
        (repo / "AGENTS.md").write_text(t.replace(old, new), encoding="utf-8")
    return go


def append(path, text):
    def go():
        with open(repo / path, "a", encoding="utf-8") as handle:
            handle.write(text)
    return go


ANCHORED = "anchored: word for word, bar the repo's own values"
BREAKS = [
    ("a word changed in the Skills table",
     agents("Load the skill when its moment comes.", "Load a skill if you like."), f"DIFF  [Skills] {ANCHORED}"),
    ("the Credit house rule taken out",
     agents("| Credit | Nothing you write credits an AI: not a commit, a pull request or a ticket. |\n", ""),
     "DIFF  [House rules] the Credit row is word for word"),
    ("the Fix rounds house rule loosened",
     agents("A builder that has finished is never resumed.", "A builder that has finished may be resumed."),
     "DIFF  [House rules] the Fix rounds row is word for word"),
    ("a double brace left in the file",
     agents("Linear team **the Linear team**", "Linear team **{{the Linear team}}**"), "FAIL  AGENTS.md holds no double brace"),
    ("a setup note left in the file",
     agents("## Skills\n", "## Skills\n\n> **Setup note. Anchored.** Left behind.\n"), "FAIL  AGENTS.md holds no setup note"),
    ("the domain document changed", append("docs/agents/domain.md", "\nOne more line.\n"),
     "FAIL  docs/agents/domain.md is identical to the master copy"),
    ("the pitfalls file missing", lambda: (repo / "docs/pitfalls.md").unlink(), "FAIL  docs/pitfalls.md is there"),
    ("the ADR folder missing", lambda: shutil.rmtree(repo / "docs/adr"), "FAIL  the folder docs/adr/ is there"),
    ("the worktrees folder not ignored by git", lambda: (repo / ".gitignore").write_text("", encoding="utf-8"),
     "FAIL  .claude/worktrees/ is there and git ignores it"),
    ("anchored text changed beside a value in Tickets",
     agents("Product work always has a ticket.", "Product work usually has a ticket."), f"DIFF  [Tickets] {ANCHORED}"),
    ("an anchored step changed in Building",
     agents("| 5. Fix | Each round of fixes goes to a fresh builder", "| 5. Fix | Each round of fixes goes to the same builder"),
     f"DIFF  [Building] {ANCHORED}"),
    ("a word changed in a part with no note of its own, under an anchored heading",
     agents("The human picks what to start. Nothing starts without that.", "The human picks what to start."),
     f"DIFF  [Deciding what to build] {ANCHORED}"),
    ("the Subagents section taken out",
     agents("## Subagents\n", "## Helpers\n"), "DIFF  [Subagents] anchored, and the heading is not in the repo's file"),
    ("the paragraph under the stack table changed",
     agents("This table is the whole list.", "This table is most of the list."),
     "DIFF  [About this repo] the paragraph under the table is word for word"),
    ("the first paragraph of Scheduled runs changed",
     agents("A scheduled run reports and never acts", "A scheduled run reports and sometimes acts"),
     "DIFF  [Scheduled runs] the first paragraph is word for word"),
]
MUST_PASS = [
    ("the repo as built", lambda: None),
    ("another Linear team and prefix in the slots",
     agents("Linear team **the Linear team**, prefix **ABC**.", "Linear team **Dev Team**, prefix **DEV**.")),
    ("another line in the new-worktree slot",
     agents("- Run the install command in every new worktree before working there. A new worktree starts without the installed packages and without a working commit hook.",
            "- Run `uv sync` in every new worktree before working there. A new worktree starts without its virtual environment.")),
    ("a house rule of the repo's own added",
     agents("| This file | If something", "| Money | Money is always a Decimal, never a float. |\n| This file | If something")),
    ("a suite taken out of the tests table, which is the repo's own",
     agents("| T5 | Production build | The product builds for production. |\n", "")),
    ("a section of the repo's own added", append("AGENTS.md", "\n## Test data and logins\n\nWhere the logins are kept.\n")),
    ("a row added to the list of what is left for later",
     agents("| Pre-production and production, with their gates | Before the first real user |",
            "| Pre-production and production, with their gates | Before the first real user |\n| A way of signing in | When the first screen needs one |")),
]

failed = 0
# Given the repo's folder alone, the check finds the skill from its own place. That can be tried only
# when the script under test sits in the skill it is checked against, as it does in use.
if pathlib.Path(check).resolve().parent.parent == skill.resolve():
    build()
    r = subprocess.run([sys.executable, "-I", check, str(repo)], capture_output=True, text=True)
    ok = r.returncode == 0 and "0 marked FAIL or DIFF" in r.stdout
    failed += not ok
    print(f"{'ok  ' if ok else 'BAD '} passes: the repo as built, given the repo's folder alone (exit {r.returncode})")
    build()
    agents("Load the skill when its moment comes.", "Load a skill if you like.")()
    r = subprocess.run([sys.executable, "-I", check, str(repo)], capture_output=True, text=True)
    ok = r.returncode == 1 and f"DIFF  [Skills] {ANCHORED}" in r.stdout
    failed += not ok
    print(f"{'ok  ' if ok else 'BAD '} fails: an anchored word changed, given the repo's folder alone (exit {r.returncode})")
else:
    print("note the check was not tried with the repo's folder alone: it does not sit in the skill it is checked against")
r = subprocess.run([sys.executable, "-I", check], capture_output=True, text=True)
ok = r.returncode == 2 and "Usage:" in r.stdout
failed += not ok
print(f"{'ok  ' if ok else 'BAD '} with no folder given, it prints how it is used and exits 2 (exit {r.returncode})")
for name, breaker in MUST_PASS:
    build()
    breaker()
    r = subprocess.run([sys.executable, "-I", check, str(skill), str(repo)], capture_output=True, text=True)
    ok = r.returncode == 0
    failed += not ok
    print(f"{'ok  ' if ok else 'BAD '} passes: {name} (exit {r.returncode})")
    if not ok:
        print("\n".join("       " + l for l in r.stdout.split("\n") if l.startswith(("FAIL", "DIFF"))))
for name, breaker, expect in BREAKS:
    build()
    breaker()
    r = subprocess.run([sys.executable, "-I", check, str(skill), str(repo)], capture_output=True, text=True)
    ok = r.returncode == 1 and expect in r.stdout
    failed += not ok
    print(f"{'ok  ' if ok else 'BAD '} fails: {name}: exit {r.returncode}, {'said' if expect in r.stdout else 'did NOT say'} \"{expect}\"")
shutil.rmtree(scratch)
sys.exit(1 if failed else 0)
