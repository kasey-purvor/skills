---
name: superpower-test-driven-development
description: Use when implementing any feature or bugfix, before writing implementation code
---

# Test-Driven Development (TDD)

## Overview

Write the test first. Watch it fail. Write minimal code to pass.

**Core principle:** If you didn't watch the test fail, you don't know if it tests the right thing.

**Violating the letter of the rules is violating the spirit of the rules.**

## When to Use

**Always:**
- New features
- Bug fixes
- Refactoring
- Behavior changes

**Exceptions (ask your human partner):**
- Throwaway prototypes
- Generated code
- Configuration files

Thinking "skip TDD just this once"? Stop. That's rationalization.

## The Iron Law

```
NO PRODUCTION CODE WITHOUT A FAILING TEST FIRST
```

Test first is the default, not an option. Code written before its test is a departure from that default: say so in your report. Do not delete it: write the test now, then prove the test can fail with the break-it check below. A test nobody has seen fail proves nothing.

## Before the First Test — Agree the Plan

TDD tells you *how* to build, not *what* matters. Before the first RED, settle that with your human partner:

- What should the public interface look like?
- Which behaviours matter most? **You can't test everything** — target critical paths and complex logic, not every conceivable edge case.

List the behaviours (not implementation steps), get agreement, then start the cycle. One agreed behaviour becomes one RED→GREEN loop.

## Red-Green-Refactor

```dot
digraph tdd_cycle {
    rankdir=LR;
    red [label="RED\nWrite failing test", shape=box, style=filled, fillcolor="#ffcccc"];
    verify_red [label="Verify fails\ncorrectly", shape=diamond];
    green [label="GREEN\nMinimal code", shape=box, style=filled, fillcolor="#ccffcc"];
    verify_green [label="Verify passes\nAll green", shape=diamond];
    refactor [label="REFACTOR\nClean up", shape=box, style=filled, fillcolor="#ccccff"];
    next [label="Next", shape=ellipse];

    red -> verify_red;
    verify_red -> green [label="yes"];
    verify_red -> red [label="wrong\nfailure"];
    green -> verify_green;
    verify_green -> refactor [label="yes"];
    verify_green -> green [label="no"];
    refactor -> verify_green [label="stay\ngreen"];
    verify_green -> next;
    next -> red;
}
```

### One Test at a Time — Never Batch

Write ONE failing test, make it pass, then write the next. **Do not write all the tests up front and then all the code.**

Batching tests ahead of code tests *imagined* behaviour: you commit to the shape of things before you understand the implementation, and end up with tests that pass when behaviour breaks and break when it doesn't. Each test should respond to what the previous cycle taught you.

```
WRONG:  test1, test2, test3   then   impl1, impl2, impl3
RIGHT:  test1 → impl1  →  test2 → impl2  →  test3 → impl3
```

### RED - Write Failing Test

Write one minimal test showing what should happen.

<Good>
```typescript
test('retries failed operations 3 times', async () => {
  let attempts = 0;
  const operation = () => {
    attempts++;
    if (attempts < 3) throw new Error('fail');
    return 'success';
  };

  const result = await retryOperation(operation);

  expect(result).toBe('success');
  expect(attempts).toBe(3);
});
```
Clear name, tests real behavior, one thing
</Good>

<Bad>
```typescript
test('retry works', async () => {
  const mock = jest.fn()
    .mockRejectedValueOnce(new Error())
    .mockRejectedValueOnce(new Error())
    .mockResolvedValueOnce('success');
  await retryOperation(mock);
  expect(mock).toHaveBeenCalledTimes(3);
});
```
Vague name, tests mock not code
</Bad>

**Requirements:**
- One behavior
- Clear name
- Real code (no mocks unless unavoidable)

### Verify RED - Watch It Fail

**MANDATORY. Never skip.**

```bash
npm test path/to/test.test.ts
```

Confirm:
- Test fails (not errors)
- Failure message is expected
- Fails because feature missing (not typos)

**Test passes straight away?** Either the behaviour already exists or the test is wrong. Run the break-it check below to find out which.

**Test errors?** Fix error, re-run until it fails correctly.

### GREEN - Minimal Code

Write simplest code to pass the test.

<Good>
```typescript
async function retryOperation<T>(fn: () => Promise<T>): Promise<T> {
  for (let i = 0; i < 3; i++) {
    try {
      return await fn();
    } catch (e) {
      if (i === 2) throw e;
    }
  }
  throw new Error('unreachable');
}
```
Just enough to pass
</Good>

<Bad>
```typescript
async function retryOperation<T>(
  fn: () => Promise<T>,
  options?: {
    maxRetries?: number;
    backoff?: 'linear' | 'exponential';
    onRetry?: (attempt: number) => void;
  }
): Promise<T> {
  // YAGNI
}
```
Over-engineered
</Bad>

Don't add features, refactor other code, or "improve" beyond the test.

### Verify GREEN - Watch It Pass

**MANDATORY.**

```bash
npm test path/to/test.test.ts
```

Confirm:
- Test passes
- Other tests still pass
- Output pristine (no errors, warnings)

**Test fails?** Fix code, not test.

**Other tests fail?** Fix now.

### REFACTOR - Clean Up

After green only:
- Remove duplication
- Improve names
- Extract helpers

Keep tests green. Don't add behavior.

### Repeat

Next failing test for next feature.

## The Break-It Check — Proving a Test Can Fail

Use this whenever a test passed without you seeing it fail: the behaviour already existed, or the code was written first.

1. Before you break anything, commit the file or copy it aside, so you can prove afterwards that it is back as it was.
2. Make the smallest change to the production code that removes exactly the behaviour the test claims to check: drop the guard, flip the condition, remove the filter. Do not delete the whole function; that turns every test red and proves nothing. If no code provides the behaviour at all, the test is wrong: fix it until it fails, then leave this check and carry on from GREEN.
3. Run the test. It must fail on the assertion for that behaviour, with the message you expect. A compile error, an import error or a setup failure does not count.
4. Put the code back exactly. Compare with what you saved in step 1 (`git diff -- <file>` if you committed it, `diff` against the copy if you copied it): it must show nothing. Then run the test again and see it pass. Never commit the broken state.
5. Break one behaviour at a time, and give each behaviour its own break. A test that stays green while its behaviour is broken is not testing it: put the code back as in step 4, fix the test, then run this check again from step 1.
6. If the behaviour depends on timing, concurrency or randomness, repeat steps 2 to 4, running the test several times at steps 3 and 4: every broken run fails, every restored run passes.
7. In your report, list each test proved this way: why it was not seen failing first (the behaviour already existed, or the code came first), what you broke, and the failure message.

## The Green Bar Is Sacred — Never Fake It

When a test is RED and you can't quickly get it green, there is exactly one honest move: **make the production code satisfy the test as written.** A red bar means the code is wrong — not that the test is inconvenient.

**Forbidden — every one of these is lying about whether the code works:**

- **Weakening the assertion** — `toBe(80)` → `toBeDefined()`/`toBeTruthy()`, loosening an exact check to a partial one, or dropping a field you can't satisfy.
- **Dodging the test** — `.skip`, `xit`, an early `return`, commenting it out, or `it.only` to sideline the tests that would fail.
- **Swallowing failure** — wrapping the assertion in `try/catch`, an empty catch, or softening a `.rejects` so nothing can fail.
- **Tautological asserts** — computing the expected value with the same code you're testing, or asserting a value equals itself. Expected values are hand-derived literals, worked out independently of the implementation.
- **Blind snapshot updates** — running `-u`/`--updateSnapshot` to bless whatever came out, without reading the diff.
- **Forcing the compiler green** — `any`, `as`, or `@ts-expect-error` in the test just to make it build.
- **Mocking the thing under test** so it hands back the expected answer.
- **Special-casing the test** — production code that matches the test's particular values (a hard-coded id, say), or detects that it is running under test, so the test passes without the real rule being implemented.
- **Narrowing the run** — changing which test files the runner picks up, or accepting a run that found no tests, so the failing test never executes.
- **Buying time** — raising a test's timeout or turning on test retries until it goes green, without finding out why it was slow or flaky. A timeout that was genuinely too short may be raised; say why in your report.
- **Bending shared test data** — editing a shared fixture or helper so this test passes, when other tests rely on it. A change the ticket needs is fine: re-run every test that uses it.

**Changing the *test* is allowed only when the *specification* changed — and that is your human partner's call, said out loud, not a silent edit.** If you're stuck, say so and ask. Reporting "I made it pass" while any of the above is true is a false report.

### Gate

```
Test is RED and you're about to edit the TEST (not the code):
  STOP.
  Did the required behaviour actually change?
    NO  → the code is wrong. Fix the code.
    YES → get your human partner's explicit agreement first, THEN change the test.
  Never weaken, skip, or swallow to reach green.
```

## Before You Hand Over — Keep Only What Earns Its Place

A test helps you build, and then it runs on every change for ever. Before you report, go back over the tests you wrote. This is about tests that are green: deleting or loosening a red test is still faking the result.

- **Write the code so its decision can be called.** A script that runs from top to bottom can only be tested by running all of it. Put the deciding in a function, test that with made-up input, and keep one or two runs of the whole program for what depends on the real tools.
- **Never wait out a real timeout.** Make the timeout a setting, and give the test a few milliseconds.
- **Merge cases that take the same path.** Six inputs through one line of code are one case, or one table.
- **When your change replaces something, delete what it replaced, with its tests.** That is not weakening a test.
- **Not everything earns a kept test.** If it broke, would someone see it at once, with nothing wrong merged or shipped? A developer's launcher is the usual case. Keep one test that it works, build its edge cases test-first if that helps you, and delete those tests before you hand over. The same goes for a fix: write the failing test, make the fix, then decide whether the test stays. A test of a protection (who may see or do what) always stays.

In your report, list each test you deleted or did not keep, with one line of reason.

## Good Tests

| Quality | Good | Bad |
|---------|------|-----|
| **Minimal** | One thing. "and" in name? Split it. | `test('validates email and domain and whitespace')` |
| **Clear** | Name describes behavior | `test('test1')` |
| **Shows intent** | Demonstrates desired API | Obscures what code should do |
| **Cheapest proof** | Calls the decision with made-up input | Starts a whole program, or builds a repository, for each case of one rule |
| **No real waiting** | The timeout is a setting, milliseconds in the test | Sleeps, or waits for a real timeout to run out |

## Why Order Matters

**"I'll write tests after to verify it works"**

Tests written after code pass immediately. Passing immediately proves nothing:
- Might test wrong thing
- Might test implementation, not behavior
- Might miss edge cases you forgot
- You never saw it catch the bug

Test-first forces you to see the test fail, proving it actually tests something.

**"I already manually tested all the edge cases"**

Manual testing is ad-hoc. You think you tested everything but:
- No record of what you tested
- Can't re-run when code changes
- Easy to forget cases under pressure
- "It worked when I tried it" ≠ comprehensive

Automated tests are systematic. They run the same way every time.

**"Deleting X hours of work is wasteful"**

You do not have to delete it. But tests added afterwards pass straight away, and a pass you have never seen fail proves nothing. Keep the code, write the tests, and prove each one with the break-it check before you rely on it.

The real waste is code you can't trust. Working code without real tests is technical debt.

**"TDD is dogmatic, being pragmatic means adapting"**

TDD IS pragmatic:
- Finds bugs before commit (faster than debugging after)
- Prevents regressions (tests catch breaks immediately)
- Documents behavior (tests show how to use code)
- Enables refactoring (change freely, tests catch breaks)

"Pragmatic" shortcuts = debugging in production = slower.

**"Tests after achieve the same goals - it's spirit not ritual"**

No. Tests-after answer "What does this do?" Tests-first answer "What should this do?"

Tests-after are biased by your implementation. You test what you built, not what's required. You verify remembered edge cases, not discovered ones.

Tests-first force edge case discovery before implementing. Tests-after verify you remembered everything (you didn't).

30 minutes of tests after ≠ TDD. You get coverage, lose proof tests work.

## Common Rationalizations

| Excuse | Reality |
|--------|---------|
| "Too simple to test" | Simple code breaks. Test takes 30 seconds. |
| "I'll test after" | Tests passing immediately prove nothing. |
| "Tests after achieve same goals" | Tests-after = "what does this do?" Tests-first = "what should this do?" |
| "Already manually tested" | Ad-hoc ≠ systematic. No record, can't re-run. |
| "The code already works, the tests are a formality" | A test you have not seen fail proves nothing. Run the break-it check. |
| "I'll keep the code and test it later" | Later rarely comes. Write the test now and run the break-it check. |
| "Need to explore first" | Fine. Then throw the exploration away, or keep it and treat it as code written before its test. |
| "Test hard = design unclear" | Listen to test. Hard to test = hard to use. |
| "TDD will slow me down" | TDD faster than debugging. Pragmatic = test-first. |
| "Manual test faster" | Manual doesn't prove edge cases. You'll re-test every change. |
| "Existing code has no tests" | You're improving it. Add tests for existing code. |
| "Just loosen the assertion to get green" | Weakening a test to pass is faking the result. Fix the code. |
| "I'll `.skip` it and come back" | A skipped test is a lie of omission. Make it pass or ask for help. |

## Red Flags - STOP

- Code before test
- Test after implementation
- Test passes immediately and you moved on without the break-it check
- Can't explain why test failed
- Tests added "later"
- Rationalizing "just this once"
- "I already manually tested it"
- "Tests after achieve the same purpose"
- "It's about spirit not ritual"
- "The code already works, so the test is a formality"
- "TDD is dogmatic, I'm being pragmatic"
- "This is different because..."
- Weakening, deleting, or `.skip`-ing a test to make it pass
- Wrapping an assertion in try/catch or otherwise swallowing a failure
- Asserting a value against the code's own output (tautology)
- Running `--updateSnapshot` without reading the diff
- Saying "I made it pass" after softening the test

**All of these mean: stop and put it right before going on.** Code without a proven test gets the break-it check. A weakened test gets restored.

## Example: Bug Fix

**Bug:** Empty email accepted

**RED**
```typescript
test('rejects empty email', async () => {
  const result = await submitForm({ email: '' });
  expect(result.error).toBe('Email required');
});
```

**Verify RED**
```bash
$ npm test
FAIL: expected 'Email required', got undefined
```

**GREEN**
```typescript
function submitForm(data: FormData) {
  if (!data.email?.trim()) {
    return { error: 'Email required' };
  }
  // ...
}
```

**Verify GREEN**
```bash
$ npm test
PASS
```

**REFACTOR**
Extract validation for multiple fields if needed.

## Verification Checklist

Before marking work complete:

- [ ] Every behaviour the ticket asks for has a test, through the code's public interface
- [ ] Watched each test fail before implementing; any that did not, proved with the break-it check and reported
- [ ] Each test failed for expected reason (feature missing, not typo)
- [ ] Wrote minimal code to pass each test
- [ ] All tests pass
- [ ] Output pristine (no errors, warnings)
- [ ] Tests use real code (mocks only if unavoidable)
- [ ] Edge cases and errors covered, where a failure would be silent or would cost something
- [ ] Nothing on the forbidden list was used to reach green
- [ ] Expected values are hand-derived, not recomputed by the code under test
- [ ] Went back over the tests you wrote, and each one kept earns its place

Can't check all boxes? Go back and close the gap before you report done.

## When Stuck

| Problem | Solution |
|---------|----------|
| Don't know how to test | Write wished-for API. Write assertion first. Ask your human partner. |
| Test too complicated | Design too complicated. Simplify interface. |
| Must mock everything | Code too coupled. Use dependency injection. |
| Test setup huge | Extract helpers. Still complex? Simplify design. |

## Debugging Integration

Bug found? Write failing test reproducing it. Follow TDD cycle. Test proves fix and prevents regression.

Never fix bugs without a test. Whether that test stays once the fix is in is settled by "Before You Hand Over" above.

## Testing Anti-Patterns

When adding mocks or test utilities, read @testing-anti-patterns.md to avoid common pitfalls:
- Testing mock behavior instead of real behavior
- Adding test-only methods to production classes
- Mocking without understanding dependencies

## Final Rule

```
Production code → its test was seen failing:
  before the code was written (the default), or
  by the break-it check, reported, when the code came first
Otherwise → not TDD
```

No exceptions without your human partner's permission.
