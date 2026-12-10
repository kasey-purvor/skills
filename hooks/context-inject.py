#!/usr/bin/env python3
"""SessionStart and SubagentStart hook: put a repo's context files in front of an agent.

Does nothing unless the repo has docs/agents/domain.md, so it is safe to register
globally. Where that file exists it prints, trimmed:

  docs/agents/domain.md   whole
  CONTEXT.md              each term, the first sentence of its meaning, the words to avoid
  docs/rulings.md         each ruling in force: date, tags, the ruling
  docs/decisions.md       the same, where a repo still has the file under its old name
  docs/pitfalls.md        each trap: date, tags, symptom and fix
  docs/adr/               each ADR's file name and title
  the handbook's shared pitfalls, trimmed like a repo's

Where a repo has none of one of its own, the text says so in one line ("No terms yet.",
"No rulings in force.", "No pitfalls at present.", "No ADRs yet."). With nothing printed, an
agent cannot tell "none" from "not shown", and opens the file to find out. A repo with
several vocabularies is pointed at its CONTEXT-MAP.md.

The budget is a total. Over it, the largest file gives way to a summary (for an entry
file, its tags with counts) until the rest fits. The first part alerts the agent to
tell the user, via its parent for a subagent. Claude Code sets a lower ceiling of
its own: once one hook command's text passes about 10,000 characters it saves the text
to a file and shows the agent only the first 2 KB. Each command gets its own 10,000,
so the text is split into parts and the hook is registered once for each part:

  python3 context-inject.py --part 1/32
  python3 context-inject.py --part 2/32   ... and so on

Each command works out the whole text and prints its own part, or nothing if the text
ended in an earlier part. With no --part there is one part. If the text needs more
parts than there are, the largest file gives way, as it does over the budget.

Registered for SessionStart, the commands serve the main agent. Claude Code runs that event
for the main session only, so the same commands are registered for SubagentStart as well.
There the text goes only to the agent types in SUBAGENTS, and any other subagent is given
nothing. A matcher in the settings cannot make that choice: a subagent spawned with a name
runs as a teammate, and Claude Code then gives the hook the name in place of the type. So
the hook is registered with no matcher and works the type out itself (see subagent_type).

A subagent's text opens by naming the repo's folder. The files are read in the folder the
session is in, and a subagent may be sent to work in another repo.

Settings (environment):
  CLAUDE_CONTEXT_BUDGET     tokens, default 80000 (estimated as characters / 3.5)
  CLAUDE_CONTEXT_HANDBOOK   the handbook's topics folder
"""
import json
import math
import os
import re
import subprocess
import sys
from collections import Counter

BUDGET = 80_000
CHARS_PER_TOKEN = 3.5
# Characters. Measured 25 Nov 2026 on Claude Code 2.1.332: 11,950 characters came through
# as a 2 KB preview and a file path.
HOOK_LIMIT = 9_500

DOMAIN = "docs/agents/domain.md"
VOCABULARY = "CONTEXT.md"
RULINGS = "docs/rulings.md"
# The same file under the name it had until November 2026. A repo set up before then may still have it.
RULINGS_OLD = "docs/decisions.md"
PITFALLS = "docs/pitfalls.md"
ADRS = "docs/adr"
# A repo with several vocabularies has this file at its root, saying where each one is.
VOCABULARY_MAP = "CONTEXT-MAP.md"
# The subagents that are given the text when they start, by the name of their agent definition.
# The bug hunter is left out on purpose: it reads only the code of a change. `code-reviewer` was
# the ticket reviewer's type until 30 November 2026, and is kept for a session that started
# before then and may still send one.
SUBAGENTS = ("builder", "ticket-reviewer", "frontend-verifier", "code-reviewer")
# The handbook topic that holds the anti-patterns and the traps shared by every repo.
HANDBOOK = os.environ.get("CLAUDE_CONTEXT_HANDBOOK") or os.path.expanduser("~/.claude/skills/dev-standards-handbook/topics")
SHARED = ("pitfalls.md",)

# An entry is one line: <date> · [tags] · <headline> · <named fields>. Detail sits beneath it, indented.
ENTRY = re.compile(r"^\d{4}-\d{2}-\d{2} · ")
TAGS = re.compile(r"^\S+ · \[([^\]]*)\] · ")
NAMED_FIELD = re.compile(r" · (?:why|from|superseded by|seen|source|see): ")
SUPERSEDED = re.compile(r" · superseded by: *([^·]*)")
NOT_SUPERSEDED = ("", "—", "-")

# A vocabulary entry: **Term**: then its meaning, then _Avoid_: words.
TERM = re.compile(r"^\*\*(.+?)\*\*:?\s*(.*)$")
AVOID = re.compile(r"^_Avoid_:?\s*(.*)$")
FIRST_SENTENCE = re.compile(r"^(.*?[.!?])(?:\s|$)")


def git(folder, *args):
    """One line of git's answer about a folder; empty if git fails or it is not a repo."""
    try:
        return subprocess.run(["git", "-C", folder, *args], capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def repo_root(cwd):
    """The top folder of the git repo (or worktree) that cwd is in; cwd itself if none."""
    return git(cwd, "rev-parse", "--show-toplevel") or cwd


def read_at(root):
    """Which commit and branch the files were read at, as words; empty outside a git repo."""
    commit = git(root, "rev-parse", "--short", "HEAD")
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD")
    return f" at commit {commit} on branch {branch}" if commit else ""


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return ""


def lead_process():
    """The id of the Claude Code process that runs the hook, and when that process started.

    Both as a team file records them: the id is the one Claude Code gives in CLAUDE_PID, and
    the start time is field 22 of /proc/<id>/stat. The start time is None where it cannot
    be read.
    """
    pid = os.environ.get("CLAUDE_PID") or ""
    try:
        with open(f"/proc/{pid}/stat", encoding="utf-8", errors="replace") as handle:
            # The second field is the command's name in brackets, and may itself hold spaces.
            fields = handle.read().rpartition(")")[2].split()
    except OSError:
        return pid, None
    return pid, fields[19] if len(fields) > 19 else None


def team_members(given):
    """The members of the team of the session the hook runs in; none if they cannot be read.

    Claude Code keeps a team file for each session, under its config folder:
    teams/session-<the first 8 characters of a session id>/config.json. Its `members` each
    have a `name` and an `agentType`. Its `leadProcess` has the `pid` of the Claude Code
    process that leads the team, and that process's start time as `procStart`. Agent teams
    are marked experimental, so all of this may change.

    Measured 27 Nov 2026 on Claude Code 2.1.332. The folder is named for the session id the
    process started with. After /clear the session has a new id, the hook is given the new
    one, and the folder keeps its old name. So when no folder carries the id the hook was
    given, the team is the one led by the process that runs the hook. A session that is left
    and resumed gets a folder under its own id again.

    A session that is killed leaves its folder behind, and a later process can be given the
    same id. So a team counts as led by this process only if its start time matches too,
    where the start time can be read. If more than one team still counts, none is used.
    """
    teams = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "teams")
    named = f"session-{str(given.get('session_id') or '')[:8]}"
    try:
        folders = [named] if os.path.isdir(os.path.join(teams, named)) else sorted(os.listdir(teams))
    except OSError:
        return []
    pid, started = lead_process()
    led = []
    for folder in folders:
        try:
            with open(os.path.join(teams, folder, "config.json"), encoding="utf-8") as handle:
                team = json.load(handle)
            if folder == named:
                return list(team["members"])
            lead = team["leadProcess"]
            if str(lead["pid"]) == pid and (started is None or str(lead.get("procStart")) == started):
                led.append(list(team["members"]))
        except (OSError, ValueError, LookupError, TypeError):
            continue
    return led[0] if len(led) == 1 else []


def subagent_type(given):
    """The type of the subagent that is starting, as its agent definition names it.

    Claude Code gives the hook that type, except for a subagent spawned with a name. That one
    runs as a teammate, and the hook is given its name instead. The session's team file lists
    each teammate's name with its type, and a teammate is in it before the hook runs, so a
    name is looked up there. If the team cannot be read or does not list the name, the answer
    is what the hook was given, and an agent that is not known to be one of SUBAGENTS is
    given nothing.

    A name can be taken again by a newer agent, so the newest entry of a name is the one
    used. A teammate that is named exactly as one of SUBAGENTS is taken for that type
    without a look at the file: the hook cannot tell such a name from the type.
    """
    kind = given.get("agent_type") or ""
    if kind in SUBAGENTS:
        return kind
    try:
        for member in reversed(team_members(given)):
            if member.get("name") == kind:
                return member.get("agentType") or kind
    except AttributeError:
        pass
    return kind


def main_folder(root):
    """The repo's main folder: `root` itself, or the folder that `root` is a worktree of."""
    common = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return os.path.dirname(common) if os.path.basename(common) == ".git" else root


def budget():
    """The most characters to print across every part."""
    try:
        tokens = int(os.environ.get("CLAUDE_CONTEXT_BUDGET") or BUDGET)
    except ValueError:
        tokens = BUDGET
    return tokens * CHARS_PER_TOKEN


def which_part(arguments):
    """(this part, how many parts) from `--part 2/4`; (1, 1) when it is absent or unreadable."""
    try:
        this, count = arguments[arguments.index("--part") + 1].split("/")
        this, count = int(this), int(count)
    except (ValueError, IndexError):
        return 1, 1
    return (this, count) if 1 <= this <= count else (1, 1)


def trim_entries(text):
    """Each entry cut to its date, tags and headline, under its section heading.

    Returns (headings and entries as lines, the entries alone).

    Left out: superseded entries, detail beneath an entry, prose, code blocks, and a
    heading with nothing under it. A line that has the separator but not the shape of
    an entry goes in whole, so a badly written entry is never silently lost. An entry
    written as a `###` heading with prose and no line goes in as its name.
    """
    lines, entries, heading, name, in_code = [], [], None, None, False

    def keep(entry):
        nonlocal heading
        if heading:
            lines.append(f"{heading}:")
            heading = None
        lines.append(entry)
        entries.append(entry)

    for line in text.splitlines() + ["## "]:
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code or line[:1].isspace():
            continue
        if line.startswith(("## ", "### ")):
            if name:
                keep(name)
            name = line[4:].strip() if line.startswith("### ") else None
            if line.startswith("## "):
                heading = line[3:].strip()
            continue
        if ENTRY.match(line):
            name = None
            superseded = SUPERSEDED.search(line)
            if superseded and superseded.group(1).strip() not in NOT_SUPERSEDED:
                continue
            named = NAMED_FIELD.search(line)
            keep(line[: named.start()] if named else line)
        elif " · " in line:
            keep(line)
    return lines, entries


def tag_summary(entries, path):
    """What stands in for an entry file that is over the budget: its tags, with counts."""
    counts, untagged = Counter(), 0
    for entry in entries:
        tags = TAGS.match(entry)
        names = [tag.strip() for tag in tags.group(1).split(",") if tag.strip()] if tags else []
        counts.update(names)
        untagged += not names
    if not counts:
        return f"{len(entries)} entries, too many to show here. Read {path} before your first command."
    listed = ", ".join(f"{tag} ({count})" for tag, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])))
    rest = f"; {untagged} with no tag" if untagged else ""
    return f"{len(entries)} entries, too many to show here. Tags: {listed}{rest}. Before working in an area, search {path} for a tag."


def trim_vocabulary(text):
    """Each term with the first sentence of its meaning and the words to avoid for it.

    Returns (the lines, the terms alone).
    """
    terms, in_meaning = [], False
    for line in text.splitlines():
        term = TERM.match(line)
        if term:
            terms.append({"term": term.group(1), "meaning": [term.group(2)], "avoid": ""})
            in_meaning = True
            continue
        if not terms:
            continue
        avoid = AVOID.match(line)
        if avoid:
            terms[-1]["avoid"] = avoid.group(1).strip()
        if avoid or not line.strip() or line.startswith("#"):
            in_meaning = False
        elif in_meaning:
            terms[-1]["meaning"].append(line.strip())
    lines = []
    for entry in terms:
        meaning = " ".join(part for part in entry["meaning"] if part)
        first = FIRST_SENTENCE.match(meaning)
        line = f"{entry['term']}: {first.group(1) if first else meaning}"
        lines.append(f"{line} Avoid: {entry['avoid']}" if entry["avoid"] else line)
    return lines, [entry["term"] for entry in terms]


def adr_titles(folder):
    """One line for each ADR: its file name and its title."""
    try:
        names = sorted(name for name in os.listdir(folder) if name.endswith(".md"))
    except OSError:
        return []
    lines = []
    for name in names:
        title = next((line[2:].strip() for line in read(os.path.join(folder, name)).splitlines() if line.startswith("# ")), "")
        lines.append(f"{name} · {title}" if title else name)
    return lines


def none_section(path, line):
    """A section that says a file holds nothing.

    A repo with none of something is told so: with no section printed at all, "none" reads
    the same as "not shown", and an agent opens the file to find out.
    """
    return {"path": path, "note": "", "body": line, "summary": line, "labels": set()}


def entry_section(path, shown_as, note):
    lines, entries = trim_entries(read(path))
    labels = set(lines) - set(entries)  # the section headings inside the file
    return {"path": shown_as, "note": note, "body": "\n".join(lines), "summary": tag_summary(entries, shown_as), "labels": labels}


def lower_headings(text):
    """The document's own headings two levels down, so they sit beneath this text's.

    A line inside a code block is left as written: the domain document shows the shape
    of an ADR there, and that shape starts with a `# ` heading.
    """
    lines, in_code = [], False
    for line in text.splitlines():
        if line.startswith("```"):
            in_code = not in_code
        elif not in_code and line.startswith("#"):
            line = "##" + line
        lines.append(line)
    return "\n".join(lines)


def gather(root):
    """Every section, each with the summary that stands in for it when over the budget."""
    domain = lower_headings(read(os.path.join(root, DOMAIN)).strip())
    vocabulary, terms = trim_vocabulary(read(os.path.join(root, VOCABULARY)))
    adrs = adr_titles(os.path.join(root, ADRS))
    if vocabulary:
        vocabulary_section = {
            "path": VOCABULARY, "note": "each term cut to its first sentence; use these words, and open the file for the rest",
            "body": "\n".join(vocabulary),
            "summary": f"Too many to show with their meanings. Terms: {', '.join(terms)}.",
        }
    elif os.path.isfile(os.path.join(root, VOCABULARY_MAP)):
        vocabulary_section = none_section(
            VOCABULARY_MAP, f"This repo has several vocabularies: {VOCABULARY_MAP} says where each one is.")
    else:
        vocabulary_section = none_section(VOCABULARY, "No terms yet.")
    # The rulings file may be under its old name, or under both. A name with no ruling in force
    # has no lines and is not printed, so that a file that is not there is not headed.
    rulings = [entry_section(os.path.join(root, name), name, "rulings in force; each one's reason is in the file")
               for name in (RULINGS, RULINGS_OLD)]
    if not any(section["body"] for section in rulings):
        only_old = os.path.isfile(os.path.join(root, RULINGS_OLD)) and not os.path.isfile(os.path.join(root, RULINGS))
        rulings = [none_section(RULINGS_OLD if only_old else RULINGS, "No rulings in force.")]
    pitfalls = entry_section(os.path.join(root, PITFALLS), PITFALLS, "traps in this repo; each one's count and source are in the file")
    if not pitfalls["body"]:
        pitfalls = none_section(PITFALLS, "No pitfalls at present.")
    return [
        {
            "path": DOMAIN, "note": "whole",
            "body": domain,
            "summary": "Too long to show here. Read it before you change any context file.",
        },
        vocabulary_section,
        *rulings,
        pitfalls,
        {
            # A repo with no ADR is told so: with nothing printed, "none" reads the same as "not shown".
            "path": f"{ADRS}/", "note": "titles only; read an ADR before working in its area" if adrs else "",
            "body": "\n".join(adrs) or "No ADRs yet.",
            "summary": f"{len(adrs)} ADRs, too many to show here. List the folder and read the ones for your area.",
        },
    ] + [
        entry_section(os.path.join(HANDBOOK, name), os.path.join(HANDBOOK, name), "anti-patterns, and the traps shared by every repo; the file has the detail")
        for name in SHARED
    ]


def split(sections, intro):
    """The text as parts of at most HOOK_LIMIT characters each, cut at line ends.

    A file cut in two is headed again, as continued, in the next part, and so is the
    section of it that the cut fell in.
    """
    room = HOOK_LIMIT - 200  # the lines that wrap a part
    parts, current, size = [], [intro, ""], len(intro) + 2
    for section in sections:
        if not section["body"]:
            continue
        heading = f"## {section['path']}" + (f" ({section['note']})" if section["note"] else "")
        block = [heading, ""] + [line[:room] for line in section["body"].splitlines()] + [""]
        label = None
        for index, line in enumerate(block):
            if line in section.get("labels", ()):
                label = line
            need = len(line) + 1
            if index == 0:  # a heading is never left as the last line of a part
                need += 2 + len(block[2])
            if size + need > room:
                parts.append(current)
                current = [f"## {section['path']} (continued)", ""] if index > 1 else []
                if current and label and label != line:
                    current.append(f"{label} (continued)")
                size = sum(len(kept) + 1 for kept in current)
            current.append(line)
            size += len(line) + 1
    parts.append(current)
    return ["\n".join(part).strip() for part in parts]


def fit(sections, intro, most, count):
    """The parts, with the largest section swapped for its summary until all of it fits."""
    parts = split(sections, intro)
    size = sum(map(len, parts))
    if size > most:
        intro = (
            f"Context budget exceeded. The hook needed about {math.ceil(size / CHARS_PER_TOKEN):,} "
            f"tokens before summarising, over the {int(most / CHARS_PER_TOKEN):,}-token budget. "
            "Tell the user in your next update that the hook used its summary fallback. "
            "If you are a subagent, relay this alert to your parent agent so it can tell the user.\n\n"
            + intro
        )

    summarised = set()
    while size > most or len(parts) > count:
        left = [index for index, section in enumerate(sections) if index not in summarised and section["body"]]
        if not left:
            break
        largest = max(left, key=lambda index: len(sections[index]["body"]))
        sections[largest]["body"] = sections[largest]["summary"]
        sections[largest]["note"] = ""
        summarised.add(largest)
        parts = split(sections, intro)
        size = sum(map(len, parts))
    return parts[:count]


def wrap(parts, this):
    """One part as the agent sees it, saying which part it is when there are several."""
    if len(parts) == 1:
        return f"<repo-context>\n{parts[0]}\n</repo-context>"
    lead = "" if this == 1 else f"Continued: part {this} of {len(parts)} of this repo's context files.\n\n"
    return f'<repo-context part="{this} of {len(parts)}">\n{lead}{parts[this - 1]}\n</repo-context>'


def main():
    try:
        given = json.load(sys.stdin)
    except ValueError:
        given = {}
    if not isinstance(given, dict):
        given = {}
    event = given.get("hook_event_name") or "SessionStart"
    if event == "SubagentStart" and subagent_type(given) not in SUBAGENTS:
        return
    root = repo_root(given.get("cwd") or os.getcwd())
    if not os.path.isfile(os.path.join(root, DOMAIN)):
        return
    this, count = which_part(sys.argv)
    if event == "SubagentStart":
        # A subagent may be sent to work in another repo than the one the session is in, and
        # the files are read in the session's folder. So its text says which repo they are from:
        # the main folder, since the session may sit in one worktree and the subagent in another.
        opening = (
            f"The context files of the repo at {main_folder(root)}, read by a subagent-start hook{read_at(root)} "
            "and trimmed. They are for work in that repo or in a worktree of it. If your work is in another "
            "repo, set these aside and read that repo's own, as your instructions say to do when this text "
            "is not there. "
        )
    else:
        opening = f"This repo's context files, read by a session-start hook{read_at(root)} and trimmed. "
    intro = (
        opening +
        "This stands in for reading them before your first command: do not read them again in full. "
        "The files hold the reasons and the detail: open one only when a line here matters to your work. "
        "If the folder has been pulled since, a file may hold newer lines than these."
    )
    parts = fit(gather(root), intro, budget(), count)
    if this > len(parts):
        return
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": wrap(parts, this)}}))


if __name__ == "__main__":
    main()
