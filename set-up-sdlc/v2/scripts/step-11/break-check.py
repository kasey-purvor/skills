"""Prove the demo check can fail: break the demo one way at a time, in a copy, and run the check.

Usage: python3 -I break-check.py <check-demo.py> <AGENTS-demo.md> <source AGENTS.md> <scratch folder>

Each break must make the check exit 1 and print the line named for it.
The demo itself is never written to.
"""
import pathlib
import subprocess
import sys

check, demo_path, source, scratch = sys.argv[1:5]
demo = pathlib.Path(demo_path).read_text(encoding="utf-8")
scratch = pathlib.Path(scratch)
scratch.mkdir(parents=True, exist_ok=True)


def once(text, old, new):
    assert text.count(old) == 1, f"{old!r} found {text.count(old)} times"
    return text.replace(old, new)


BREAKS = [
    ("a word of kept text changed",
     lambda t: once(t, "A builder that has finished is never resumed.", "A builder that has finished is rarely resumed."),
     "the demo differs from the source file"),
    ("a row of a table dropped",
     lambda t: once(t, "| Credit | Nothing you write credits an AI: not a commit, a pull request or a ticket. |\n", ""),
     "the demo differs from the source file"),
    ("a note taken out from under its heading",
     lambda t: t[: t.index("> **Setup note. Keep as written.** This table is the one place")]
     + t[t.index("Load the skill when its moment comes."):],
     "no note under the heading '## Skills'"),
    ("a slot that opens and does not close",
     lambda t: once(t, "**{{OrgAssist}}**", "**{{OrgAssist**"),
     "a slot opens and does not close on its line"),
    ("a slot that closes and never opened",
     lambda t: once(t, "| {{You}} |", "| You}} |"),
     "a slot closes that never opened"),
    ("a note with no blank line after it",
     lambda t: once(t, "Each has a note of its own.\n\nWork is in one of two modes.", "Each has a note of its own.\nWork is in one of two modes."),
     "the note is not followed by a blank line"),
    ("a blockquote that is not a setup note",
     lambda t: once(t, "## Skills\n", "## Skills\n\n> A stray quote.\n"),
     "a blockquote that is not a setup note"),
    ("a line added to kept text",
     lambda t: once(t, "- All building happens in a worktree, never in the main folder.", "- Builders may work anywhere.\n- All building happens in a worktree, never in the main folder."),
     "the demo differs from the source file"),
]

failed = 0
for name, breaker, expect in BREAKS:
    broken = scratch / "AGENTS-demo.broken.md"
    broken.write_text(breaker(demo), encoding="utf-8")
    r = subprocess.run([sys.executable, "-I", check, str(broken), source], capture_output=True, text=True)
    ok = r.returncode == 1 and expect in r.stdout
    failed += not ok
    print(f"{'ok  ' if ok else 'BAD '} {name}: exit {r.returncode}, {'said' if expect in r.stdout else 'did NOT say'} \"{expect}\"")
    broken.unlink()

r = subprocess.run([sys.executable, "-I", check, demo_path, source], capture_output=True, text=True)
print(f"{'ok  ' if r.returncode == 0 else 'BAD '} the demo as it is: exit {r.returncode}")
sys.exit(1 if failed or r.returncode else 0)
