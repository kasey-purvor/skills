"""Check that the setup skill's demo is well formed.

Usage: python3 -I check-demo.py <AGENTS-demo.md>

A setup does not run this. It is for whoever changes the demo: run it after any change.
To see whether a repo's file still agrees with the demo's anchored sections, run check-setup.py
on that repo. Its DIFF lines show where the two have parted.

It checks that

  - every note is a block of lines that each start with ">", whose first line starts with
    "> **Setup note", sits straight under a heading and is followed by one blank line;
  - no other blockquote is in the file;
  - every heading of the first two levels has a note, and every note but the first opens by
    saying which kind its section is: "Anchored", "Standard set", "This repo's own" or
    "The first paragraph is anchored";
  - the double braces pair up on each line.

It prints what it counted. Exit 0 when every check passes, 1 otherwise.
"""
import pathlib
import re
import sys

NOTE_START = "> **Setup note"
HEADING = re.compile(r"^(#{1,6}) (.+)$")
KINDS = ("Anchored", "Standard set", "This repo's own", "The first paragraph is anchored")


def main():
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        sys.exit(0 if sys.argv[1:2] in (["-h"], ["--help"]) else 2)
    demo_path = pathlib.Path(sys.argv[1])
    if not demo_path.is_file():
        sys.exit(f"FAIL  there is no demo at {demo_path}")
    lines = demo_path.read_text(encoding="utf-8").split("\n")
    problems, notes, plain = [], [], []

    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith(NOTE_START):
            start, block = i, []
            while i < len(lines) and lines[i].startswith(">"):
                block.append(lines[i])
                i += 1
            notes.append((start, block))
            if not (start >= 2 and lines[start - 1] == "" and HEADING.match(lines[start - 2])):
                problems.append(f"line {start + 1}: the note does not sit straight under a heading")
            if not (i < len(lines) and lines[i].strip() == ""):
                problems.append(f"line {start + 1}: the note is not followed by a blank line")
            continue
        if line.startswith(">"):
            problems.append(f"line {i + 1}: a blockquote that is not a setup note")
        plain.append(line)
        i += 1

    noted = {start - 2 for start, _ in notes}
    for n, line in enumerate(lines):
        m = HEADING.match(line)
        if m and len(m.group(1)) <= 2 and n not in noted:
            problems.append(f"line {n + 1}: no note under the heading {line.strip()!r}")
    for k, (start, block) in enumerate(notes):
        opening = re.match(r"> \*\*Setup note\.?\s*(.*?)\*\*", block[0])
        kind = opening.group(1).strip() if opening else None
        if kind is None:
            problems.append(f"line {start + 1}: the note's opening is not in bold")
        elif k == 0:
            if kind:
                problems.append(f"line {start + 1}: the first note explains the file, and names no kind")
        elif not kind.startswith(KINDS):
            problems.append(f"line {start + 1}: the note does not open with one of the kinds: {kind!r}")

    slots = 0
    for line in plain:
        depth = 0
        for mark in re.findall(r"\{\{|\}\}", line):
            if mark == "{{":
                depth += 1
                slots += 1
                if depth > 1:
                    problems.append(f"a double brace opens inside another: {line.strip()[:70]}")
            else:
                depth -= 1
                if depth < 0:
                    problems.append(f"a double brace closes that never opened: {line.strip()[:70]}")
                    depth = 0
        if depth != 0:
            problems.append(f"a double brace opens and does not close on its line: {line.strip()[:70]}")

    for p in problems:
        print(f"FAIL  {p}")
    if not problems:
        print("ok    the demo is well formed")
    headings = sum(1 for line in lines if HEADING.match(line))
    note_words = sum(len(" ".join(l.lstrip("> ") for l in block).split()) for _, block in notes)
    print(f"      headings: {headings}   notes: {len(notes)}   values in double braces: {slots}")
    print(f"      words: {len(' '.join(lines).split())} in the demo, {note_words} of them in notes")
    sys.exit(1 if problems else 0)


main()
