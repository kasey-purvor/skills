"""The closing search of version 2 (DEV-26, step 12). Reads only; changes nothing.

Usage: python3 -I closing-search.py counts                  lines that match, by rule and by file
       python3 -I closing-search.py lines [<rule> ...]      the lines themselves, for every rule or the ones named
       python3 -I closing-search.py lines-for <file prefix> [...]   the lines in the files whose path starts so

It looks for the words of each rule that the core holds (Org Assist's AGENTS.md and its domain
document) in every live skill, in the four agent definitions (the builder, the ticket reviewer,
the bug hunter and the frontend verifier), and in the hooks. The point is to find a second home
for a rule: a place outside the core that states it again, or states something else. A line that
only points at the repo's instructions, or that is the skill's own procedure, is not a second
home. Telling them apart takes a reader: this script only finds the lines.

Left out, because each is a copy of the core by design or is not live:
  set-up-sdlc/AGENTS-demo.md, set-up-sdlc/domain.md, set-up-sdlc/placeholders/   the setup skill's copies
  _archive/, synced/                                                             retired skills, old versions and working papers; a vendor's skills
This script lives in the archive too, with the other papers of version 2, since 30 November.
The step 8 search (search-git-rules.py) used wide patterns for the git rules alone. These are
narrow on purpose: they look for a rule being stated, not for every mention of its subject.
"""
import pathlib
import re
import sys

SKILLS = pathlib.Path("/home/kasey/.claude/skills")
AGENTS = pathlib.Path("/home/kasey/.claude/agents")
HOOKS = pathlib.Path("/home/kasey/dev_wsl/infrastructure/tools/claude-hooks")
AGENT_FILES = ["builder.md", "ticket-reviewer.md", "bug-hunter.md", "frontend-verifier.md"]
HOOK_FILES = ["orient-gate.sh", "write-guard.sh", "worktree-guard.sh", "context-inject.py"]
SKIP = ("set-up-sdlc/AGENTS-demo.md", "set-up-sdlc/domain.md", "set-up-sdlc/placeholders/")

I = re.IGNORECASE
RULES = [
    # (key, the rule in the core, patterns)
    ("models", "House rules, Models: which model a subagent runs on", [
        (r"\bOpus\b|\bSonnet\b|\bHaiku\b|\bFable\b", 0), (r"extra-high|xhigh", I), (r"\bSol\b|\bLuna\b|\bAstra\b", 0),
    ]),
    ("reviews", "House rules, Reviews: every change is reviewed, ask first, documents need none", [
        (r"without asking", I), (r"ask(s|ed|ing)? (the human|the user|him|them)? ?(first|before|once)", I),
        (r"needs? no review", I), (r"which reviews", I), (r"(only|just) documents|documents only", I),
        (r"reviewed before", I),
    ]),
    ("fix-rounds", "House rules, Fix rounds: a finished builder is never resumed; the same reviewer checks the fix", [
        (r"fresh builder", I), (r"\bresum(e|es|ed|ing)\b", I), (r"same reviewer", I),
    ]),
    ("credit", "House rules, Credit: nothing credits an AI", [
        (r"co-?authored", I), (r"credits? (an AI|Claude)", I), (r"generated (with|by)", I), (r"attribut", I),
    ]),
    ("naming-layout", "House rules, Naming and Layout", [
        (r"kebab-case|snake_case|PascalCase|camelCase", 0), (r"by feature|technical layer|feature folder|entry file", I),
    ]),
    ("decisions", "House rules, Decisions: recorded on the ticket when they happen", [
        (r"change of scope", I), (r"only in the chat", I), (r"before any handoff", I),
    ]),
    ("secrets", "House rules, Secrets", [
        (r"credential", I), (r"never (print|log|paste|quote)", I),
    ]),
    ("other-sessions", "House rules, Other sessions: tell them before starting; only the main agent does", [
        (r"other sessions?", I), (r"\bclash", I), (r"the agent the human is talking to", I),
    ]),
    ("this-file", "House rules, This file: tell the human when a line goes untrue", [
        (r"untrue", I), (r"stopp?(s|ed)? fitting", I),
    ]),
    ("statuses", "Tickets: what In Progress, In Review and Done mean, and who moves a ticket", [
        (r"\bIn Review\b", 0), (r"\bIn Progress\b", 0), (r"final proof", I), (r"test evidence", I),
        (r"\bis Done\b|\bDone (when|after|at)\b|\bto Done\b|sets? Done", 0),
    ]),
    ("ticket-authority", "Tickets: who may file or change a ticket", [
        (r"never files?", I), (r"fil(e|es|ing) (a|one|new|the|any) (new )?tickets?", I),
        (r"changes? nothing on a ticket", I), (r"no other subagent", I), (r"only on the human's (yes|say)", I),
    ]),
    ("sends-another", "Subagents: none of them sends another", [
        (r"sends? another", I), (r"dispatch(es|ing)? (a|another|its own) (sub)?agent", I),
        (r"spawn(s|ing)? (a|another|its own) (sub)?agent", I), (r"none of them", I),
        (r"(second opinion|help) from a subagent", I),
    ]),
    ("context-files", "Context files: ask first, and who may write each", [
        (r"ask the human first", I), (r"on (their|his|the human's|a) yes", I), (r"said yes", I),
        (r"never a subagent", I), (r"wrap-up only|in a `?session-wrap-up`? only", I), (r"who may write", I),
    ]),
    ("readme", "Context files: the README is the main agent's", [
        (r"README", 0),
    ]),
    ("worktrees", "Worktrees: all building in a worktree, where they live, whose a worktree is", [
        (r"\.claude/worktrees", I), (r"main folder", I), (r"yours if you made it", I),
        (r"belongs to another session", I), (r"one branch, one worktree", I),
    ]),
    ("branch-name", "Worktrees: the branch name, and what <user> is", [
        (r"<user>", I), (r"<ticket-id>", I), (r"ascii_downcase|GitHub login", I), (r"kaseypurvor", I),
    ]),
    ("install", "Worktrees: the install command in a new worktree", [
        (r"pnpm install", I), (r"npm (install|ci)\b", I), (r"new worktree", I),
    ]),
    ("push-once", "Building: a branch is pushed once; a pull request is closed and replaced", [
        (r"pushed? only once", I), (r"cannot be updated", I), (r"closed and replaced", I),
        (r"close the pull request", I),
    ]),
    ("pull-request", "Building: the pull request is opened without asking, watched, and merged by its owner", [
        (r"do not ask first", I), (r"open(s|ed)? (a|the) pull request", I), (r"once CI is green", I),
        (r"approving review|approver", I), (r"merge(s|d)? (your|its|their) own", I), (r"stay with the pull request", I),
    ]),
    ("never", "Git: never skip the hook, force-push, reset or clean a shared branch, commit with no branch", [
        (r"no-verify", I), (r"force[- ]?push", I), (r"reset --hard", I), (r"git clean", I),
        (r"no branch checked out", I), (r"by hand", I),
    ]),
    ("local-check", "Building: the full local check, with the latest main merged in", [
        (r"pnpm check", I), (r"full local check", I), (r"latest .?main.? merged", I),
    ]),
    ("scheduled", "Scheduled runs: a run reports and never acts", [
        (r"scheduled run", I), (r"reports and never acts", I),
    ]),
    ("stack", "About this repo: anything not in the stack table is not the agent's to choose", [
        (r"not yours to choose", I), (r"has not been chosen", I), (r"stop and ask the human", I),
    ]),
]
COMPILED = [(k, w, [re.compile(p, f) for p, f in pats]) for k, w, pats in RULES]


def sources():
    """Yield (label, text) for every file searched."""
    for d in sorted(SKILLS.iterdir()):
        if not d.is_dir() or d.name in (".git", "synced", "_archive") or not (d / "SKILL.md").exists():
            continue
        for p in sorted(d.rglob("*")):
            if not p.is_file() or "__pycache__" in p.parts or p.suffix not in (".md", ".py", ".sh", ".txt", ".d2", ""):
                continue
            label = str(p.relative_to(SKILLS))
            if label.startswith(SKIP):
                continue
            try:
                yield label, p.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
    for name in AGENT_FILES:
        yield "agents/" + name, (AGENTS / name).read_text(encoding="utf-8")
    for name in HOOK_FILES:
        yield "hooks/" + name, (HOOKS / name).read_text(encoding="utf-8")


def hits(text):
    for n, line in enumerate(text.split("\n"), 1):
        keys = [k for k, _, pats in COMPILED if any(r.search(line) for r in pats)]
        if keys:
            yield n, keys, line


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "counts"
    want = sys.argv[2:]
    if mode == "counts":
        by_rule, by_file, files = {}, {}, 0
        for label, text in sources():
            files += 1
            for _, keys, _ in hits(text):
                by_file[label] = by_file.get(label, 0) + 1
                for k in keys:
                    by_rule[k] = by_rule.get(k, 0) + 1
        print(f"files read: {files}; files with a match: {len(by_file)}; lines that match: {sum(by_file.values())}")
        print("by rule:")
        for k, what, _ in RULES:
            print(f"  {by_rule.get(k, 0):4}  {k:16} {what}")
        print("by file:")
        for label, n in sorted(by_file.items()):
            print(f"  {n:4}  {label}")
        return
    if mode in ("lines", "lines-for"):
        for label, text in sources():
            if mode == "lines-for" and not any(label.startswith(w) for w in want):
                continue
            rows = [(n, keys, line) for n, keys, line in hits(text)
                    if mode == "lines-for" or not want or any(k in want for k in keys)]
            if not rows:
                continue
            print(f"\n=== {label}  ({len(rows)} lines)")
            for n, keys, line in rows:
                s = " ".join(line.split())
                shown = [k for k in keys if mode == "lines-for" or not want or k in want]
                print(f"{n:5} [{','.join(shown)}] {s[:300] + (' [...]' if len(s) > 300 else '')}")
        return
    sys.exit(__doc__)


main()
