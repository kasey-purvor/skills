"""The closing search of step 8 (DEV-33). Reads only; changes nothing.

Usage: python3 -I search-git-rules.py totals      files read and lines that match, by group
       python3 -I search-git-rules.py counts      the same by rule and by file
       python3 -I search-git-rules.py lines <group> [<group> ...]   groups: scope setup out other archive
       python3 -I search-git-rules.py lines-for <folder-or-file-prefix> [...]

It searches every live skill (each top-level folder of the skills repo that holds a SKILL.md), the
archive folder, and the agent definitions, for the words of each rule in the Worktrees section and the
Git and CI/CD section of Org Assist's AGENTS.md, and of steps 6 and 7 of its Building table.

`synced/` is left out: it is git-ignored and holds skills that a vendor syncs in. So is the setup
skill's `v2/` folder: it holds the papers of this work and this script, which describe the search.
"""
import pathlib
import re
import sys

SKILLS = pathlib.Path("/home/kasey/.claude/skills")
AGENTS = pathlib.Path("/home/kasey/.claude/agents")

# The skills this stream may edit (DEV-35, Touches), bar the setup skill, which has its own group.
SCOPE = {
    "linear", "review-code-change", "verify-frontend-change", "session-wrap-up", "handoff", "to-issues",
    "to-prd", "grill-with-docs", "improve-codebase-architecture", "prototype", "dev-standards-handbook",
}
SETUP = {"set-up-sdlc"}
OUT = {"stream", "codex-dispatch"}
AGENT_FILES = ["builder.md", "code-reviewer.md", "reddit-researcher.md"]

I = re.IGNORECASE
RULES = [
    # (key, what the rule is, patterns)
    ("worktree", "building happens in a worktree; where worktrees live; another session's worktree", [
        (r"worktree", I), (r"main (folder|checkout|working (tree|copy|directory))", I),
        (r"stays on .?main", I), (r"(another|other) session", I), (r"did not start", I),
    ]),
    ("one-branch", "one branch, one worktree, one pull request", [
        (r"one branch", I), (r"one pull request", I), (r"one PR\b", 0), (r"one worktree", I),
        (r"single (branch|pull request|PR\b)", I), (r"(pull requests?|PRs?|branch(es)?) of (its|their) own", I),
        (r"(its|their) own (branch|pull request|PR\b)", I),
    ]),
    ("branch", "branches are cut from origin/main and named <user>/<ticket-id>-<slug>", [
        (r"origin/main", I), (r"\bbranch", I), (r"<user>", I), (r"<slug>", I), (r"checkout -b", I),
        (r"git (switch|checkout)", I),
    ]),
    ("install", "run the install command in every new worktree", [
        (r"pnpm install", I), (r"npm (install|ci)\b", I), (r"frozen-lockfile", I),
        (r"install (the )?(dependencies|packages)", I),
    ]),
    ("push", "pushed once the review is clean and the full local check has passed; pushed only once", [
        (r"\bpush", I),
    ]),
    ("local-check", "the full local check passes before a push, with the latest main merged in", [
        (r"pnpm check", I), (r"(full|whole) (local )?check", I), (r"local check", I),
        (r"check:(lint|types|secrets|tests|build|e2e)", I), (r"latest .?main", I), (r"up to date with", I),
    ]),
    ("pull-request", "reaches main only through a pull request; a pull request is closed and replaced", [
        (r"pull request", I), (r"\bPRs?\b", 0), (r"gh pr\b", I),
    ]),
    ("merge", "merged once CI is green and the review is clean", [
        (r"\bmerg", I),
    ]),
    ("approve", "one approving review, from an account other than the author's", [
        (r"approving review", I), (r"approv\w* (the |a |this |that |your |its )?(pull request|PR\b|review\b)", I),
        (r"--approve", I), (r"approver", I), (r"(second|another|other) account", I),
        (r"other than the author", I),
    ]),
    ("never", "never skip the hook, force-push, reset or clean a shared branch, commit with no branch", [
        (r"no-verify", I), (r"(commit|git|pre-commit|pre-push) hook", I), (r"pre-commit", I),
        (r"lefthook", I), (r"husky", I), (r"reset --hard", I), (r"git clean", I),
        (r"\bforce[- ]?push", I), (r"--force\b", I), (r"force-with-lease", I),
        (r"no branch checked out", I), (r"detached", I),
    ]),
    ("by-hand", "never change a database or an environment by hand", [
        (r"by hand", I), (r"\bmanually\b", I),
    ]),
    ("commit", "any rule about committing", [
        (r"\bcommit", I),
    ]),
    ("ci", "CI: the required checks, and what a documents-only change runs", [
        (r"\bCI\b", 0), (r"continuous integration", I), (r"required check", I),
        (r"(only documents|documents only|docs-only)", I),
    ]),
    ("git", "git itself", [
        (r"\bgit\b", I), (r"rebase", I), (r"\bstash", I), (r"cherry-pick", I),
    ]),
    ("checkout", "the shared checkout, the working tree", [
        (r"checkout", I), (r"working tree", I), (r"shared (branch|folder|copy)", I),
    ]),
    ("repo-commands", "the database commands, Docker, watching CI, the gates", [
        (r"(dev|build|seed):db", I), (r"pnpm (dev|build|test)\b", I), (r"\bdocker\b", I),
        (r"watch(es|ed|ing)? (CI|the checks|the pull request|the run)", I), (r"\bgates?\b", I),
    ]),
]
COMPILED = [(k, w, [re.compile(p, f) for p, f in pats]) for k, w, pats in RULES]


def group_of(top):
    if top in SCOPE:
        return "scope"
    if top in SETUP:
        return "setup"
    if top in OUT:
        return "out"
    if top == "_archive":
        return "archive"
    return "other"


def text_files(folder):
    for p in sorted(folder.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        try:
            yield p, p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue


def sources():
    """Yield (group, label, path, text)."""
    for d in sorted(SKILLS.iterdir()):
        if not d.is_dir() or d.name in (".git", "synced"):
            continue
        if d.name != "_archive" and not (d / "SKILL.md").exists():
            continue
        for p, t in text_files(d):
            label = str(p.relative_to(SKILLS))
            if label.startswith("set-up-sdlc/v2/"):
                continue
            yield group_of(d.name), label, p, t
    for name in AGENT_FILES:
        p = AGENTS / name
        if p.exists():
            yield "scope", "agents/" + name, p, p.read_text(encoding="utf-8")


def hits(text):
    for n, line in enumerate(text.split("\n"), 1):
        keys = [k for k, _, pats in COMPILED if any(r.search(line) for r in pats)]
        if keys:
            yield n, keys, line


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "counts"
    if mode == "counts":
        files = {}
        by_group = {}
        per_file = {}
        for g, label, _, t in sources():
            files[g] = files.get(g, 0) + 1
            for _, keys, _ in hits(t):
                per_file[(g, label)] = per_file.get((g, label), 0) + 1
                for k in keys:
                    by_group[(g, k)] = by_group.get((g, k), 0) + 1
        print("files read, by group:", files)
        keys = [k for k, _, _ in RULES]
        print("lines that match, by group and rule:")
        print("  group    " + " ".join(f"{k[:9]:>9}" for k in keys))
        for g in ("scope", "setup", "out", "other", "archive"):
            print(f"  {g:8} " + " ".join(f"{by_group.get((g, k), 0):>9}" for k in keys))
        print("lines that match, by file:")
        for (g, label), n in sorted(per_file.items()):
            print(f"  {g:8} {n:4}  {label}")
        return
    if mode == "totals":
        tot = {}
        for g, label, _, t in sources():
            n = sum(1 for _ in hits(t))
            a = tot.setdefault(g, [0, 0, 0])
            a[0] += 1
            a[1] += 1 if n else 0
            a[2] += n
        for g in ("scope", "setup", "out", "other", "archive"):
            a = tot.get(g, [0, 0, 0])
            print(f"{g:8} files read: {a[0]:3}   files with a match: {a[1]:3}   lines that match: {a[2]}")
        print("all      files read:", sum(a[0] for a in tot.values()), "  lines that match:", sum(a[2] for a in tot.values()))
        return
    if mode in ("lines", "lines-for"):
        want = sys.argv[2:]
        for g, label, _, t in sources():
            if mode == "lines" and g not in want:
                continue
            if mode == "lines-for" and not any(label.startswith(w) for w in want):
                continue
            rows = list(hits(t))
            if not rows:
                continue
            print(f"\n=== {label}  ({len(rows)} lines)")
            for n, keys, line in rows:
                s = line.strip()
                if len(s) > 330:
                    s = s[:330] + " [...]"
                print(f"{n:5} [{','.join(keys)}] {s}")
        return
    sys.exit("unknown mode")


main()
