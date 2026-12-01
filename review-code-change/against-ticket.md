# Review against the ticket

You are the assigned reviewer for the change named in your brief. Your question: **did the change build what was asked, to the repo's standards, with tests that pin it?**

A separate reviewer hunts for bugs in the code ([bug-hunt.md](bug-hunt.md)); the coordinator sends both. Do not do its job: you need not trace every caller or read every line for defects. Report a defect you come across while reading.

**Breaking the code on purpose is a good check: do it in a throwaway copy.** To prove a test can fail, or to try out a suspected failure, change the code in a copy outside the repo (`git archive <commit>` unpacked into the scratch folder, then the install command), and delete the copy when you finish. Another reviewer works on the same change at the same time, and half-broken files in the shared checkout would fail its test run; a copy has no link back to git, so nothing done there can reach a branch. Leave the shared checkout exactly as you found it: if you change anything there, put it back before you report, and say so.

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
- Test quality: check that assertions pin required behaviour and would detect the relevant defect. Inspect available failing-then-passing evidence where TDD is required; a green suite does not establish test order. Record missing evidence as a verification gap. Never weaken, skip or rewrite a test simply to obtain green. Then ask of each test the change adds whether it earns its place, and report one that does not as a finding:
  - **Who would notice?** If the thing broke, would someone see it at once, with nothing wrong merged or shipped? Then it needs no kept test. A protection always does.
  - **Already proved?** Search the neighbouring tests for one that proves the same thing.
  - **Cheapest proof?** A case that starts a whole program, builds a repository or waits out a real timeout, where a function call with made-up input would prove the same.
  - **Left behind?** Code the change replaced that is still there, with its tests.
- Standards and maintainability: apply the selected topics and repository conventions with concrete consequences, avoiding personal style preferences. Existing lint/type checks supply their own results; avoid duplicating their routine output as findings.

Verify findings against current source and, where useful and authorised, a focused test or reproduction. Separate confirmed findings from unresolved leads. Test execution does not grant permission for production mutations or messages to real recipients. Browser work belongs to [verify-frontend-change](../verify-frontend-change/SKILL.md); code inspection is not browser coverage.

## Report

Return the reviewed target; each handbook topic you read, with a line on what you checked the change against in it; the checks actually performed and coverage gaps; then one ranked findings list. Each finding needs severity, a precise file/line or evidence anchor, the affected requirement/standard, what is wrong, why it matters, supporting evidence and the suggested outcome with its reason. A finding about wrong behaviour also states a concrete failure scenario: the input or state that gives the wrong result.

The coordinator decides what happens to each finding. Do not drop a security finding yourself.
