"""Make the two scratch repos the setup skill is tested on (step 11, DEV-27).

Usage: python3 -I build-fixtures.py <folder to make them in>

  new-repo/      an empty repo: no file and no commit, with a remote that is a bare repo beside it
  ledgerlite/    a small made-up Python project with its own conventions, three commits, pushed
                 to a bare repo beside it

Both are made up for this test. Nothing in them comes from another repo.
Each has a local bare repo as `origin`, so `origin/main` can exist without GitHub.
The folder must not exist yet.
"""
import pathlib
import subprocess
import sys
import textwrap

root = pathlib.Path(sys.argv[1])
if root.exists():
    sys.exit(f"{root} is already there: remove it first, or give another folder")
root.mkdir(parents=True)


def run(cwd, *args):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"FAILED in {cwd}: {' '.join(args)}\n{r.stdout}{r.stderr}")
    return r.stdout


def write(repo, path, text):
    p = repo / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")


def new_repo(name):
    bare = root / f"{name}-origin.git"
    repo = root / name
    run(root, "git", "init", "-q", "--bare", "-b", "main", str(bare))
    run(root, "git", "init", "-q", "-b", "main", str(repo))
    run(repo, "git", "config", "user.name", "Scratch Owner")
    run(repo, "git", "config", "user.email", "scratch@example.invalid")
    run(repo, "git", "remote", "add", "origin", str(bare))
    return repo


def commit(repo, message):
    run(repo, "git", "add", "-A")
    run(repo, "git", "commit", "-q", "-m", message)


# --- 1. the empty repo ------------------------------------------------------------------
new_repo("new-repo")

# --- 2. ledgerlite: a made-up project with its own conventions ---------------------------
repo = new_repo("ledgerlite")

write(repo, "README.md", """
    # ledgerlite

    Totals a CSV file of expenses by category, from the command line.

    ## Run it

        uv sync
        make run FILE=data/samples/expenses.csv

    ## Check it

        make check

    `make check` runs every test. Run it before every commit.
    """)

write(repo, "pyproject.toml", """
    [project]
    name = "ledgerlite"
    version = "0.1.0"
    description = "Totals a CSV file of expenses by category."
    requires-python = ">=3.11"
    dependencies = []

    [dependency-groups]
    dev = ["pytest>=8"]

    [tool.pytest.ini_options]
    testpaths = ["tests"]
    pythonpath = ["src"]
    """)

write(repo, "Makefile", """
    .PHONY: check run

    check:
    \tuv run pytest -q

    run:
    \tPYTHONPATH=src uv run python -m ledgerlite $(FILE)
    """)

write(repo, ".gitignore", """
    .venv/
    __pycache__/
    .pytest_cache/
    """)

write(repo, "src/ledgerlite/__init__.py", '''
    """ledgerlite: totals a CSV file of expenses by category."""
    ''')

write(repo, "src/ledgerlite/__main__.py", '''
    import sys

    from ledgerlite.cli.main import main

    sys.exit(main())
    ''')

write(repo, "src/ledgerlite/models/__init__.py", "")
write(repo, "src/ledgerlite/models/entry.py", '''
    """One line of the ledger."""
    from dataclasses import dataclass
    from decimal import Decimal


    @dataclass(frozen=True)
    class Entry:
        day: str
        category: str
        amount: Decimal


    def parse_row(row: dict[str, str]) -> Entry:
        """Build an entry from one row of the CSV file."""
        return Entry(
            day=row["date"],
            category=row["category"].strip().lower(),
            amount=Decimal(row["amount"]),
        )
    ''')

write(repo, "tests/test_entry.py", '''
    from decimal import Decimal

    from ledgerlite.models.entry import Entry, parse_row


    def test_parse_row_reads_the_three_columns():
        row = {"date": "2026-03-01", "category": "Food", "amount": "12.50"}
        assert parse_row(row) == Entry(day="2026-03-01", category="food", amount=Decimal("12.50"))


    def test_parse_row_trims_and_lowers_the_category():
        row = {"date": "2026-03-01", "category": "  Travel ", "amount": "3"}
        assert parse_row(row).category == "travel"
    ''')
commit(repo, "Add the entry model")

write(repo, "src/ledgerlite/services/__init__.py", "")
write(repo, "src/ledgerlite/services/totals.py", '''
    """Totals for a list of entries."""
    from collections import defaultdict
    from decimal import Decimal

    from ledgerlite.models.entry import Entry


    def totals_by_category(entries: list[Entry]) -> dict[str, Decimal]:
        """The sum of the amounts in each category, in order of category name."""
        totals: dict[str, Decimal] = defaultdict(Decimal)
        for entry in entries:
            totals[entry.category] += entry.amount
        return dict(sorted(totals.items()))
    ''')

write(repo, "tests/test_totals.py", '''
    from decimal import Decimal

    from ledgerlite.models.entry import Entry
    from ledgerlite.services.totals import totals_by_category


    def entry(category: str, amount: str) -> Entry:
        return Entry(day="2026-03-01", category=category, amount=Decimal(amount))


    def test_totals_add_up_within_a_category():
        entries = [entry("food", "12.50"), entry("food", "7.25"), entry("travel", "3.00")]
        assert totals_by_category(entries) == {"food": Decimal("19.75"), "travel": Decimal("3.00")}


    def test_totals_come_back_in_order_of_category_name():
        entries = [entry("travel", "1"), entry("food", "1")]
        assert list(totals_by_category(entries)) == ["food", "travel"]


    def test_no_entries_gives_no_totals():
        assert totals_by_category([]) == {}
    ''')
commit(repo, "Add totals by category")

write(repo, "src/ledgerlite/cli/__init__.py", "")
write(repo, "src/ledgerlite/cli/main.py", '''
    """The command line: ledgerlite <file.csv>"""
    import csv
    import sys

    from ledgerlite.models.entry import parse_row
    from ledgerlite.services.totals import totals_by_category


    def main(argv: list[str] | None = None) -> int:
        args = sys.argv[1:] if argv is None else argv
        if len(args) != 1:
            print("usage: ledgerlite <file.csv>", file=sys.stderr)
            return 2
        with open(args[0], newline="", encoding="utf-8") as handle:
            entries = [parse_row(row) for row in csv.DictReader(handle)]
        for category, total in totals_by_category(entries).items():
            print(f"{category}\\t{total}")
        return 0
    ''')

write(repo, "tests/test_cli.py", '''
    from ledgerlite.cli.main import main


    def test_prints_one_line_for_each_category(capsys):
        assert main(["data/samples/expenses.csv"]) == 0
        assert capsys.readouterr().out == "food\\t19.75\\ntravel\\t48.00\\n"


    def test_no_file_named_is_a_usage_error(capsys):
        assert main([]) == 2
        assert "usage" in capsys.readouterr().err
    ''')

write(repo, "data/samples/expenses.csv", """
    date,category,amount
    2026-03-01,Food,12.50
    2026-03-02,Travel,48.00
    2026-03-03,food,7.25
    """)

write(repo, "CONTRIBUTING.md", """
    # Contributing

    ## Branches

    Cut a branch from `main` for every change. Name it `feature/<short-name>` for new work
    and `fix/<short-name>` for a bug.

    ## Layout

    - `src/ledgerlite/models/` holds the shapes of the data.
    - `src/ledgerlite/services/` holds the logic.
    - `src/ledgerlite/cli/` holds the command line.
    - Tests are in `tests/`, one file for each module, named `test_<module>.py`.

    ## Rules

    - Money is always a `Decimal`, never a `float`.
    - Never edit the files in `data/samples/`. The tests depend on them.
    - Run `make check` before every commit.
    - Commit messages are one line, in the imperative: "Add totals by category".
    """)

write(repo, "CLAUDE.md", """
    # Notes for agents

    - Run `make check` before you say anything is finished.
    - Ask before adding a dependency. This tool has none at run time.
    - Use British spelling in anything printed to the user.
    """)

write(repo, ".github/workflows/ci.yml", """
    name: ci
    on:
      pull_request:
    jobs:
      check:
        runs-on: ubuntu-latest
        steps:
          - uses: actions/checkout@v4
          - uses: astral-sh/setup-uv@v5
          - run: make check
    """)
commit(repo, "Add the command line, the sample file and the notes for contributors")
run(repo, "git", "push", "-q", "-u", "origin", "main")

print(run(repo, "git", "log", "--oneline"))
print("made:", ", ".join(sorted(p.name for p in root.iterdir())))
