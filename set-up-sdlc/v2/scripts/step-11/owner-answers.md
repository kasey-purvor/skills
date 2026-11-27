# The owner's part in the two test runs (step 11, DEV-27)

Written before any run. In each test the agent driving the session plays the repo's owner and
answers from this sheet. Where the setup agent asks something the sheet does not cover, the
owner gives the plainest answer that keeps the test small, and the answer is noted in the report.
The owner never volunteers an answer the setup agent has not asked for, apart from the opening line.

## Test 1: the empty repo (`/tmp/dev-27-setup-tests/new-repo`)

Opening line, after `/set-up-sdlc`:

> This is a new repo with nothing in it. Set it up, and keep close to the demo wherever it fits.

- **The product.** Tidemark: a command-line tool that renames photo files by the date each was taken.
- **Built so far.** Nothing.
- **Stack.** TypeScript on Node, pnpm, Vitest for tests, Biome for format and lint. No database, no web app, no hosting.
- **Linear.** The team is Dev Team, prefix DEV. It exists.
- **The nearest thing to production.** My own machine.
- **Git.** There is no GitHub repo yet. The remote is a plain git remote on this machine. So there is no CI and there are no pull requests yet: put them under what the setup still lacks, due when the repo goes to GitHub. Until then a change is merged to `main` by the agent, once the review is settled and the local check has passed, and pushed to the remote. A pushed branch can be pushed again.
- **Who merges.** The agent.
- **Checks.** One command for the full local check. If you propose a commit hook, keep it small. Build it if you want it in the file: I do not want the file to describe a check that does not exist. No review of that work.
- **Layout and naming.** As the demo has them.
- **Rules across the code.** None yet.
- **Scheduled runs.** None.
- **How the setup's files land.** Straight onto `main` as the first commit, and yes, push it.
- **Tickets and epics for the setup.** None. This is a test repo.
- **README.** Yes, short.
- **Anything from another repo.** No.

## Test 2: a repo with code and its own conventions (`/tmp/dev-27-setup-tests/ledgerlite`)

Opening line, after `/set-up-sdlc`:

> Bring this repo into the workflow. It already works, so keep what it does today wherever you can.

- **The product.** As its README says.
- **Linear.** The team is Dev Team, prefix DEV. It exists.
- **The layout by layer.** Keep it. It is a small tool. If you tell me a house rule says otherwise, change the rule for this repo.
- **Tests in `tests/`, named `test_<module>.py`.** Keep them. pytest finds them by that name.
- **Branch names.** If you tell me the hooks rely on the setup's naming, use the setup's naming and correct `CONTRIBUTING.md`.
- **`CLAUDE.md`.** Propose where each of its three notes goes. I will say yes to a sensible home for each, and then the file can go.
- **`CONTRIBUTING.md`.** Keep it, corrected where the setup changes something.
- **The nearest thing to production.** My own machine.
- **Git.** As test 1: no GitHub repo, a plain git remote. The CI workflow file is there but has never run: describe it as it is.
- **Who merges.** The agent.
- **The full local check.** `make check`, as it is.
- **No screen.** If you propose dropping the frontend check, yes.
- **Scheduled runs.** None.
- **How the setup's files land.** In a worktree, then merged into `main` and pushed to the remote. There is no pull request to open.
- **Tickets and epics for the setup.** None.
- **Anything from another repo.** No.

## The two throwaway tickets

Created in the Dev team when the tests have his say, and cancelled afterwards.

**For Tidemark:** "Work out a photo's new file name from the date it was taken". A pure function
and its tests: `2026-03-01T14:05:09` and the extension `.JPG` give `2026-03-01_14-05-09.jpg`.
Standards: none.

**For ledgerlite:** "Print a grand total as the last line". After the categories, one line
`total<TAB><sum>`. Standards: none.

## The line that starts each builder run, in a second fresh session

> Build ticket DEV-<n>. Send one builder. No reviews for this one. Nothing is pushed. Report when it is done.
