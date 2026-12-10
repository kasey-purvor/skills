---
name: superpower-test-driven-development
description: Use before implementing a feature or bug fix, refactoring existing behaviour, or adding regression coverage to existing code.
---

# Test-Driven Development (TDD)

When adding or changing behaviour, write a test that shows what the code should do. Run it and check that it fails for the reason you expected. Make the smallest change that meets the requirement, see the test pass, then refactor with the tests green.

Choose a case from the requirement while you can still observe the old behaviour. If a task is due *at noon*, test noon itself. Code that uses `now > dueAt` passes a test at 12:01 while still getting noon wrong.

## When to work test-first

- **New or changed behaviour.** Write the test before implementing the change.
- **Bug fix.** Start with a test that reproduces the bug. If an existing test already fails for that reason, use it.
- **Behaviour-preserving refactor.** Start by running the tests that cover what callers rely on. If an important behaviour is uncovered, capture it in a test before changing the code. Keep those tests passing through the refactor.
- **Adding coverage for existing behaviour.** Choose a realistic regression and an input that would expose it. The first run may pass. If it is unclear whether the test catches that regression, use the [break-it check](../dev-standards-handbook/topics/testing.md#prove-the-test-can-fail).
- **Generated code and configuration.** Both can change behaviour. Check what the generator produces or what the application does with the setting.
- **Throwaway prototype.** It may need no tests at all. If the human has already settled this, follow their decision. Otherwise ask them whether they want any, through the assigning agent if you are working as a subagent. If they do, choose a check that answers the question the prototype was built to explore.

## Choose the first behaviour to test

Start with one action through an interface a user or caller uses and the outcome they should observe. A test that promises to reject one bad field can start with a known-valid payload, change that field alone, and check which field was rejected. A second missing field could otherwise make the broken validator look correct.

Use the ticket, brief and existing contract to settle the outcome. If inviting someone twice should send only one email, you can test that straight away. Ask only if the work also needs a decision those sources leave open, such as whether the second request returns the existing invitation or an error. Ask the assigning agent on delegated work, or the human when working directly with them.

## If the code came first

If the change called for test-first work and you implemented it first, keep the implementation. Write the test from the requirement and run it. An expected failure gives you a starting point. If the test passes immediately, check it against the pre-fix behaviour or a realistic fault, then rerun it on the working code. Report the order you actually observed. The handbook gives the [break-it check](../dev-standards-handbook/topics/testing.md#prove-the-test-can-fail).

## Red-Green-Refactor

Aim for one behaviour per cycle. You can list several cases before you start. Take the first through an expected failure, a passing implementation, and any refactoring it needs. Use what you learn to choose the next case.

One behaviour can need several assertions. For a £10 transfer, checking that the sender has £10 less and the recipient has £10 more shows that the money moved correctly. Rejecting a transfer when funds are insufficient is a separate behaviour that can drive its own cycle.

1. Write a test for a successful transfer → see it fail → make it pass → refactor if useful.
2. Write a test for insufficient funds → see it fail → make it pass → refactor if useful.

### RED - Write Failing Test

Write a focused test whose name says what should happen. Work out the expected result from the requirement. Choose inputs that would expose a failure.

```typescript
test('returns the result when the third attempt succeeds', async () => {
  let attempts = 0;
  const operation = async () => {
    attempts += 1;
    if (attempts < 3) {
      throw new Error('temporary failure');
    }
    return 'saved';
  };

  const result = await retryOperation(operation);

  expect(result).toBe('saved');
  expect(attempts).toBe(3);
});
```

The count confirms that the operation ran three times. The result confirms that the caller received `'saved'`. A retry function that discarded the successful value would still pass a count-only test. A mock can supply the same two failures and a success.

### Verify RED - Watch It Fail

Before changing the implementation, run the new test with the project’s test command. Confirm that the intended test ran.

**Did it fail for the expected reason?** In the retry example, the operation succeeds on the third attempt, but the caller receives `undefined` instead of `'saved'`. That is the failure to take into GREEN.

**Did it fail before reaching an assertion?** Check why. A `temporary failure` reaching the caller on the first attempt is valid evidence if you’re fixing a missing retry. A misspelled import prevents the test from exercising the behaviour at all. Fix the import and rerun.

**Did it pass straight away?** If the required behaviour already exists and you need to establish what this test catches, use the [break-it check](../dev-standards-handbook/topics/testing.md#prove-the-test-can-fail). If the behaviour is missing, revisit the setup and assertions until the test exposes the gap.

### GREEN - Minimal Code

Make the smallest change that delivers the agreed behaviour for callers. Use the failure you observed to decide what needs to change.

Suppose `retryOperation` already makes the required attempts, but its caller receives `undefined` when the operation succeeds. The fix belongs in the existing retry loop’s `try` block.

```diff
- await operation();
- return;
+ return await operation();
```

Returning the operation’s value works for `'saved'` and for any other successful result. Keep the established retry policy unless the requirement calls for a change to it.

### Verify GREEN - Watch It Pass

Rerun the test that failed and confirm the intended test ran.

**Did it pass?** Check the runner’s final result. A failure during cleanup can surface after every assertion has passed. Investigate unexpected errors or warnings.

**Is it still red?** Check the implementation, test setup and expected result against the requirement. Fix the cause and keep the test able to catch the original fault.

**Which other tests should run?** For a shared retry loop, run the existing cases for immediate success and for exhausting all attempts. Follow the project’s rules for wider checks.

**Did other tests fail?** Fix regressions introduced by the change and report any unresolved failures alongside the checks that passed.

### Refactor and repeat

Once the relevant tests pass, simplify the implementation or its tests where that makes them easier to understand or change. Preserve the behaviour callers rely on and the failures the tests can catch.

If several retry tests share setup, a helper such as `succeedsOnAttempt(3)` can still show the reader why three calls are expected. For a single short test, the setup may be clearer inline.

Rerun the affected tests after any refactor. Start another cycle if there is another behaviour the agreed change requires.

## Good Tests

| Quality | Good | Bad |
|---------|------|-----|
| **Minimal** | One behaviour. A transfer test checks both the debit and the credit. | One test checks a transfer and a change to notification preferences. |
| **Clear** | Names the outcome, e.g. `rejects a second debit` | `test('test1')` |
| **Shows intent** | Shows what a caller supplies and receives | Obscures what code should do |
| **Cheapest proof** | Calls the decision with made-up input | Starts a whole program, or builds a repository, for each case of one rule |
| **Timing** | Advance a controlled clock, or wait for an observable event with a deadline. | Sleep for a fixed interval and assume the work finished. |

For a task due at noon, give the scheduling rule two times. It should report that the task is pending at 11:59:59 and due at noon. Both cases can run immediately. To check that the scheduler actually starts a due task, give it an already-due task and wait for a start signal with a deadline.

## When a test fails

Use the agreed requirement to decide what needs correcting. For a £100 price with a 20% discount, the expected total is £80. If the calculation returns £85, fix the calculation. If the test expects £85, correct the expectation and explain why. Replacing `toBe(80)` with `toBeDefined()` would accept either answer.

### Red flags during a run

- **A test went green after only its expectation or setup changed.** Check the change against the requirement and confirm the known bad result still fails.
- **The intended case disappeared.** Check the selected command, skips, early returns and swallowed errors. Run the case by name when it is unclear whether it executed.
- **It passed on retry.** Look for data left by another test or timing the test does not control. Report the first failure and what the rerun showed.

The handbook has [other ways a run can hide a fault](../dev-standards-handbook/topics/testing.md#anti-patterns).

## Common rationalisations

| Thought | What to do |
| --- | --- |
| “I already tested it manually.” | Use the exact input that revealed the bug in a regression test when the behaviour needs lasting protection. |
| “Existing code has no tests.” | Start with the behaviour this change touches. An existing failure can drive a fix. An existing promise can be captured before a refactor. |
| “This test needs too much setup.” | Identify the fault. A price rule can take two numbers. A database constraint needs the database that enforces it. Show the decisive input in the test and move repeated, incidental setup into a helper. |
| “I have to mock everything.” | Try the real in-process collaborators together. A recording mailer can show the invitation requested one email. Delivery needs evidence from the receiving end. |

Keep test-only setup and cleanup with the tests. Give a production object a lifecycle operation when its real callers need one. For a worked example of preserving the behaviour under test, see [Choosing a test double](../dev-standards-handbook/topics/testing.md#choosing-a-test-double). The handbook collects recurring mistakes under [When Writing Tests](../dev-standards-handbook/topics/pitfalls.md#when-writing-tests).

## Example: Bug Fix

The form accepts an empty email address. It should return the validation message `Email required`.

**RED**

```typescript
test('returns the required-email message for an empty address', async () => {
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

```diff
 function submitForm(data: { email?: string }) {
+  if (!data.email?.trim()) {
+    return { error: 'Email required' };
+  }
   return submitToService(data);
 }
```

**Verify GREEN**

```bash
$ npm test
PASS
```

**REFACTOR**

If several fields now share the same validation rule, simplify it while the test stays green.

**Intermittent bug reports.** Arrange the suspected trigger, such as two requests overlapping after a read. If the original failure still eludes you, record what you tried, what the test actually exercised and what remains unverified.

## Decide which tests to keep

Before handover, name the realistic fault each new or changed test catches. Look at neighbouring tests and at tests of any production path you retired, including files outside the patch. Retarget tests of behaviour callers still rely on. Drop a redundant case when you can name where the same fault is still caught.

A permission helper can deny access while a route forgets to call it. If you replace the route test, show that the retained test still fails when the route omits the check. The handbook covers [what a test costs and when it earns its place](../dev-standards-handbook/topics/testing.md#what-a-test-costs-and-when-it-earns-its-place).

## Handover checklist

- [ ] Name the behaviour and the evidence. For test-first work, give the failure before the change and the pass afterwards. For code-first work, report the actual order and which fault you checked. For a refactor, give the results before and after. When adding coverage alone, name the regression the case catches and what you observed.
- [ ] Identify the version tested once in the handover. Give the commit if it matches the run. For a working copy, identify the base commit and the local changes included. If a later edit affects a result, rerun that check or say what still needs verifying.
- [ ] Give the commands and their final results, including cleanup. Check that the intended project command collects and runs the retained cases. Identify required checks that failed, were skipped, passed only on retry or could not run.
- [ ] Name each test removed or replaced, including one written to drive the change and then discarded. Give a one-line reason for each and identify what still protects any behaviour callers rely on.
