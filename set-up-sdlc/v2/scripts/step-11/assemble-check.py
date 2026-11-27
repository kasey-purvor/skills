"""Put a repo together from the setup skill's files alone, and check it against the skill's own list.

Usage: python3 -I assemble-check.py <the skill's folder> <the hooks folder> <a fresh scratch folder>

No agent is involved. It shows that the files fit together: that a repo holding exactly
what "What must exist at the end" lists is one the two hooks act in. It does not show
what an agent makes of the skill.
"""
import json
import pathlib
import shutil
import subprocess
import sys

skill, hooks, scratch = (pathlib.Path(a) for a in sys.argv[1:4])
repo = scratch / "repo"
if scratch.exists():
    sys.exit(f"{scratch} is already there: give a fresh folder")
repo.mkdir(parents=True)

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(f"{'ok  ' if ok else 'FAIL'} {name}{': ' + detail if detail else ''}")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def hook(script, payload, *args):
    cmd = [str(hooks / script), *args]
    if script.endswith(".py"):
        cmd = [sys.executable, *cmd]
    return subprocess.run(cmd, input=json.dumps(payload), capture_output=True, text=True, cwd=repo)


def strip_demo(text):
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        if lines[i].startswith("> **Setup note"):
            while i < len(lines) and lines[i].startswith(">"):
                i += 1
            i += 1  # the blank line after the note
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out).replace("{{", "").replace("}}", "")


edit = {"tool_name": "Edit", "cwd": str(repo), "tool_input": {"file_path": str(repo / "AGENTS.md")}}
start = {"hook_event_name": "SessionStart", "source": "startup", "cwd": str(repo), "session_id": "assemble-check"}

git("init", "-q", "-b", "main")
git("config", "user.name", "Scratch")
git("config", "user.email", "scratch@example.invalid")

# Before anything from the skill is in the repo: neither hook acts.
(repo / "AGENTS.md").write_text("# Agent instructions\n", encoding="utf-8")
git("add", "-A")
git("commit", "-q", "-m", "A repo with nothing from the setup")
r = hook("write-guard.sh", edit)
check("before the setup, the write guard lets an edit in the main folder through", r.returncode == 0, f"exit {r.returncode}")
r = hook("context-inject.py", start, "--part", "1/12")
check("before the setup, the context hook prints nothing", r.stdout.strip() == "", f"{len(r.stdout)} characters")

# The setup's files, exactly as "What must exist at the end" lists them.
(repo / "AGENTS.md").write_text(strip_demo((skill / "AGENTS-demo.md").read_text(encoding="utf-8")), encoding="utf-8")
shutil.copytree(skill / "placeholders", repo, dirs_exist_ok=True)
(repo / "docs" / "agents").mkdir(parents=True)
shutil.copyfile(skill / "domain.md", repo / "docs" / "agents" / "domain.md")
(repo / ".claude" / "worktrees").mkdir(parents=True)
(repo / ".gitignore").write_text(".claude/worktrees/\n", encoding="utf-8")
git("add", "-A")
git("commit", "-q", "-m", "The setup's files")

agents = (repo / "AGENTS.md").read_text(encoding="utf-8")
check("AGENTS.md holds no note and no double brace", "Setup note" not in agents and "{{" not in agents and "}}" not in agents)
check("the domain document is identical to the master copy",
      (repo / "docs/agents/domain.md").read_bytes() == (skill / "domain.md").read_bytes())
for f in ("CONTEXT.md", "docs/rulings.md", "docs/pitfalls.md"):
    check(f"{f} is there", (repo / f).is_file())
tracked = git("ls-files").stdout.split("\n")
for d in ("docs/adr", "docs/PRD"):
    check(f"the folder {d}/ is there and git keeps it", (repo / d).is_dir() and any(t.startswith(d + "/") for t in tracked))
check(".claude/worktrees/ is there and git ignores it",
      (repo / ".claude/worktrees").is_dir() and git("check-ignore", "-q", ".claude/worktrees/x").returncode == 0)

# The two hooks that look for something in the repo now act.
r = hook("write-guard.sh", edit)
check("the write guard refuses an edit in the main folder", r.returncode == 2, f"exit {r.returncode}")
check("its message gives the worktree folder", ".claude/worktrees/" in r.stderr)
parts = [hook("context-inject.py", start, "--part", f"{n}/12").stdout for n in range(1, 13)]
text = "".join(parts)
check("the context hook prints the domain document", "docs/agents/domain.md" in text and "Who may write what" in text,
      f"{len(text)} characters in {sum(1 for p in parts if p.strip())} parts")
check("it prints no entry from the three empty files",
      "## CONTEXT.md" not in text and "## docs/rulings.md" not in text and "## docs/pitfalls.md" not in text)

# Break it: take the folder away, and the write guard stops acting.
shutil.rmtree(repo / ".claude")
r = hook("write-guard.sh", edit)
check("with .claude/worktrees/ gone, the write guard lets the edit through again", r.returncode == 0, f"exit {r.returncode}")
# Break it: take the domain document away, and the context hook prints nothing.
(repo / "docs/agents/domain.md").unlink()
r = hook("context-inject.py", start, "--part", "1/12")
check("with the domain document gone, the context hook prints nothing", r.stdout.strip() == "", f"{len(r.stdout)} characters")

print(f"\n{sum(results)} of {len(results)} checks passed")
sys.exit(0 if all(results) else 1)
