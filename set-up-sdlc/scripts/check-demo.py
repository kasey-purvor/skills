"""Check the setup skill's demo against the AGENTS.md it was taken from.

Usage: python3 -I check-demo.py <AGENTS-demo.md> <source AGENTS.md>

A setup does not run this. It is for whoever changes the demo, or the AGENTS.md the demo was
taken from: run it after either changes.

The demo is the source file plus two kinds of addition:

  - setup notes: a block of lines that each start with ">", whose first line
    starts with "> **Setup note", followed by one blank line;
  - slot marks: "{{" and "}}" around a value that is the repo's own.

With both taken out, the demo must be the source file, byte for byte.

It also checks that every heading has a note straight under it, that no other
blockquote is in the file, and that the slot marks pair up on each line.
It prints what it counted. Exit 0 when every check passes, 1 otherwise.
"""
import difflib
import pathlib
import re
import sys

NOTE_START = "> **Setup note"
HEADING = re.compile(r"^#{1,6} ")


def split_notes(lines):
    """Return (lines without notes, notes, problems)."""
    kept, notes, problems = [], [], []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith(NOTE_START):
            start = i
            block = []
            while i < len(lines) and lines[i].startswith(">"):
                block.append(lines[i])
                i += 1
            notes.append((start + 1, block))
            if i < len(lines) and lines[i].strip() == "":
                i += 1
            else:
                problems.append(f"line {start + 1}: the note is not followed by a blank line")
            continue
        if line.startswith(">"):
            problems.append(f"line {i + 1}: a blockquote that is not a setup note")
        kept.append(line)
        i += 1
    return kept, notes, problems


def check_slots(lines):
    """Return (number of slots, problems) for lines that hold no note."""
    count, problems = 0, []
    for n, line in enumerate(lines, 1):
        depth = 0
        for mark in re.findall(r"\{\{|\}\}", line):
            if mark == "{{":
                depth += 1
                count += 1
                if depth > 1:
                    problems.append(f"a slot opens inside another: {line.strip()[:70]}")
            else:
                depth -= 1
                if depth < 0:
                    problems.append(f"a slot closes that never opened: {line.strip()[:70]}")
                    depth = 0
        if depth != 0:
            problems.append(f"a slot opens and does not close on its line: {line.strip()[:70]}")
    return count, problems


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    demo_path, source_path = map(pathlib.Path, sys.argv[1:])
    if not demo_path.is_file():
        sys.exit(f"FAIL  there is no demo at {demo_path}")
    demo = demo_path.read_text(encoding="utf-8").split("\n")
    source = source_path.read_text(encoding="utf-8")

    failed = False
    kept, notes, problems = split_notes(demo)

    # 1. every heading has a note straight under it
    for n, line in enumerate(demo):
        if HEADING.match(line):
            under = demo[n + 2] if n + 2 < len(demo) else ""
            if not (n + 1 < len(demo) and demo[n + 1].strip() == "" and under.startswith(NOTE_START)):
                problems.append(f"line {n + 1}: no note under the heading {line.strip()!r}")

    # 2. the slot marks pair up
    slots, slot_problems = check_slots(kept)
    problems += slot_problems

    for p in problems:
        failed = True
        print(f"FAIL  {p}")

    # 3. without notes and slot marks, the demo is the source
    stripped = "\n".join(kept).replace("{{", "").replace("}}", "")
    if stripped == source:
        print("ok    without its notes and slot marks, the demo is the source file, byte for byte")
    else:
        failed = True
        print("FAIL  without its notes and slot marks, the demo differs from the source file:")
        diff = difflib.unified_diff(
            source.split("\n"), stripped.split("\n"), "source", "demo, stripped", lineterm="", n=1
        )
        for k, d in enumerate(diff):
            if k >= 60:
                print("      ...")
                break
            print("      " + d[:200])

    headings = sum(1 for line in demo if HEADING.match(line))
    note_words = sum(len(" ".join(block).split()) for _, block in notes)
    print(f"      headings: {headings}   notes: {len(notes)}   slots: {slots}")
    print(f"      words: {len(' '.join(demo).split())} in the demo, {note_words} of them in notes, "
          f"{len(source.split())} in the source")
    sys.exit(1 if failed else 0)


main()
