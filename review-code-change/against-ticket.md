# Review against the ticket

You are the assigned reviewer for the change named in your brief. Your question: **did the change build what was asked, to the repo's standards, with tests that pin it?**

A separate reviewer hunts for bugs in the code ([bug-hunt.md](bug-hunt.md)); the coordinator sends both. Do not do its job: you need not trace every caller or read every line for defects. Report a defect you come across while reading.

**Use a throwaway copy for a deliberate fault or a suspected failure.** Copy the exact target outside the shared checkout. For a commit, unpack `git archive <commit>` into the scratch folder. For a working-tree review, include the staged, unstaged and relevant untracked changes in the target. Use the project’s install command there if needed, and remove the copy when finished. Other reviewers may be running tests against the shared checkout. If you altered it, restore it exactly and disclose that in your report.

## The target

Review exactly the target in your brief. Read the patch and the surrounding execution paths.

## Requirements and handbook

Use the originating ticket, approved plan or supplied task as the specification. When a ticket is involved, read its description and its comments (`get_issue` and `list_comments`). A tooling change without a ticket can use its authorised task brief. Disclose missing requirements rather than inventing acceptance criteria.

Read applicable repository instructions. A hook puts the repo's context files in front of you when you start, trimmed, inside `<repo-context>`. Among them are the rulings in force, as each ruling's headline and each ADR's title. Where one bears on the change, read the ADR or the ruling's whole line, so a deliberate choice is not reported as a defect; name the ruling when you set a concern aside for that reason. If that text or a part of it (each part says "part N of M") is not in front of you, at the start or after your context is compacted, read the files yourself before you go on, and say so in your report: in a repo with a `docs/agents/domain.md`, that file and the files its "Reading them" section names, whatever that section says about a hook; in any other repo, the context files its own instructions name. Before you raise a finding, look at the rulings tagged `review`: each is the human's answer to a point an earlier review raised. Where one covers your finding, do not raise the point as new: say which ruling covers it and whether the change follows it.

A new line in `docs/rulings.md` or `docs/pitfalls.md` (or in the handbook's `topics/pitfalls.md`) inside the change is reviewed like code: it must fit the shape `docs/agents/domain.md` gives (for a handbook line, the shape at the top of `topics/pitfalls.md`) and be one the human approved: a repo line appears in the list of approved lines in your brief, which the pull request's body will carry too; a handbook line is one the human commits themselves.

Read the handbook topics on the ticket's `Standards:` line, and any your brief names, each in full, before you read the change. If the change touches a subject they do not cover, or the ticket has no such line, use the router in [dev-standards-handbook](../dev-standards-handbook/SKILL.md) to find the topic, read it too, and say so in your report. Reading an extra topic needs no one's approval. The router's reference back to the review skill does not start another review.

Calibrate rigor to the project and risk. The handbook owns topic guidance: use its frontend, identity/isolation, schema, network and deployment modifiers when applicable instead of copying permanent topic checklists here. Cite the relevant rule for a standards finding. A recommendation is not automatically a defect or permission to expand scope.

## Assess and verify

- Requirements: identify missing/incorrect behaviour and material unintended changes. Separate implementation defects from proposed specification improvements.
- **Test quality.** Use the [handbook’s testing topic](../dev-standards-handbook/topics/testing.md) to judge the evidence for the behaviour this change adds, preserves or retires.
  - **Would the test catch the named fault?** Trace the input, production path and assertion. A top-ten test with two owners still passes without a cap. A negative assertion can also pass on an empty result, any error, or a double the code never calls. Look for the observation that rules out that other explanation. [Examples of tests that miss their defect](../dev-standards-handbook/topics/testing.md#check-that-the-test-reaches-the-defect)
  - **What did the builder observe?** For test-first work, look for the same case failing for the intended reason before the fix and passing afterwards. For a refactor, existing cases passing before and after can establish the preserved behaviour. If the code came first, judge the regression evidence on its merits and record the actual order. A change that only adds coverage may pass on its first run. Check whether it distinguishes the promised behaviour from the named regression. When a material doubt remains, use the [break-it check](../dev-standards-handbook/topics/testing.md#prove-the-test-can-fail) in the disposable copy if feasible. Otherwise name the fault and the evidence still needed.
  - **Does the test earn its cost?** What would someone lose if this fault escaped? Check neighbouring tests for the same guarantee and ask whether a cheaper case could still expose it. A browser journey may justify its cost for focus or navigation when ten variations of its wording already have component coverage.
  - **What protection survives the change?** Check altered assertions, fixtures, snapshots, skips and removed tests. If a production path was replaced, look for tests still tied to it, including outside the patch. For a removed or discarded case, check the reason. For a continuing protection, identify the retained case that would catch the same failure at the boundary that matters.
  - **Did it actually run?** Match the command and result to the reviewed target, including any uncommitted changes in scope. Check that the project’s intended check collects and runs the affected tests, including any integration or browser cases outside the default command. Inspect skips, retries and the runner’s final result. Report missing evidence as a verification gap and an established loss of required coverage as a finding.
- Standards and maintainability: apply the selected topics and repository conventions with concrete consequences, avoiding personal style preferences. Existing lint/type checks supply their own results; avoid duplicating their routine output as findings.

Verify findings against current source and, where useful and authorised, a focused test or reproduction. Separate confirmed findings from unresolved leads. Test execution does not grant permission for production mutations or messages to real recipients. Browser work belongs to [verify-frontend-change](../verify-frontend-change/SKILL.md); code inspection is not browser coverage.

## Report

Return the reviewed target; each handbook topic you read, with a line on what you checked the change against in it; the checks actually performed and coverage gaps; then one ranked findings list. Each finding needs severity, a precise file/line or evidence anchor, the affected requirement/standard, what is wrong, why it matters, supporting evidence and the suggested outcome with its reason. A finding about wrong behaviour also states a concrete failure scenario: the input or state that gives the wrong result.

The coordinator decides what happens to each finding. Do not drop a security finding yourself.
