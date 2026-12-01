# Review findings

These apply to any code review, in a stream or on a lone ticket.

## What happens to a finding

1. **Fixed.** In the same change, before it merges, or in a sweep before the stream closes. A finding outside the diff but inside the stream's area is still the stream's to fix. A real defect in code the change introduces is normally fixed before it merges.
2. **Dropped by you.** A non-security finding that is trivial, or that proves wrong when checked against the code, can be dropped without asking. Record one line saying what it was and why.
3. **Covered by a ruling.** The human has already ruled on the point: a line tagged `review` in the repo's rulings file (`docs/rulings.md`) covers it. Do what the ruling says, which is to fix the finding or to drop it, and name the ruling. Do not ask again.
4. **Settled by the human.** For anything else left unfixed, suggest a ticket or dropping it, with your reason. They decide.

Raise a security finding with the human as soon as it is found, and don't drop one yourself unless a ruling covers it. If one does, follow it and do not ask again, but tell the human at once that it came up, with the ruling named.

- **A ticket** is for work the human would plausibly schedule on its own merit. It gets the `review` label and goes in the project it fits, or in the team with no project if none fits.

## The report

A reviewer subagent gives the orchestrator one ranked list: for each finding, what it is in plain words, why it matters, and the outcome it suggests.

The human gets this format, so they don't have to ask for the explanation or your judgement. Put what needs them first.

```markdown
## Review findings: VAN-160

### Needs your call (2)
1. **The search endpoint has no rate limit.**
   - What it is: anyone signed in can call it as fast as they like.
   - Why it matters: one script could slow search for everyone.
   - I suggest: a ticket in the Search project. It needs a decision on the limit and touches the gateway, which this stream does not.
2. **Three tests repeat the same setup.**
   - What it is: the same fixture is copied into three test files.
   - Why it matters: only tidiness; a change to it has to be made three times.
   - I suggest: dropping it. It is tidiness only, and nothing depends on it.

### Fixed (3)
- Missing null check on the officer name: fixed in this change.
- ...

### Covered by a ruling (1)
- No test for the plain getters on `Officer`: dropped, as you ruled on 2026-11-12 (`review`): a plain getter needs no test.

### Dropped (1)
- Rename `tmp` to `buffer` in the parser: dropped, a style preference with no effect on behaviour.
```
