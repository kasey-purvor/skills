---
name: grill-with-docs
description: Grilling session that challenges your plan against the existing domain model, sharpens terminology, and updates documentation (CONTEXT.md, ADRs and rulings as decisions crystallise). Use when user wants to stress-test a plan against their project's language and documented rulings.
---

<what-to-do>

Interview me relentlessly about every aspect of this plan until we reach a shared understanding. Walk down each branch of the design tree, resolving dependencies between decisions one-by-one. For each question, provide your recommended answer.

Ask the questions one at a time, waiting for feedback on each question before continuing.

If a question can be answered by exploring the codebase, explore the codebase instead.

</what-to-do>

<supporting-info>

## Domain awareness

During codebase exploration, also look for existing documentation:

### File structure

Most repos have a single context:

```
/
├── CONTEXT.md
├── docs/
│   ├── adr/
│   │   ├── 0001-event-sourced-orders.md
│   │   └── 0002-postgres-for-write-model.md
│   └── rulings.md
└── src/
```

If a `CONTEXT-MAP.md` exists at the root, the repo has multiple contexts. The map points to where each one lives:

```
/
├── CONTEXT-MAP.md
├── docs/
│   ├── adr/                          ← system-wide rulings
│   └── rulings.md                    ← one at the repo root, never per context
├── src/
│   ├── ordering/
│   │   ├── CONTEXT.md
│   │   └── docs/adr/                 ← context-specific rulings
│   └── billing/
│       ├── CONTEXT.md
│       └── docs/adr/
```

Setup creates these files. If one is missing, tell the human and suggest running the `set-up-sdlc` skill. Do not create it yourself. Who may write each file, and when, is in the repo's `docs/agents/domain.md`.

## During the session

### Challenge against the standards

One lens among the practices here — the grilling stays a broad design conversation, not a handbook compliance check. Early in the session, invoke the `dev-standards-handbook` skill and note which topics the plan touches; when a decision lands in a topic's territory, bring what it says into the discussion at a rigor matching the app's actual context. When the plan proposes a new module or reshapes how code is split, `topics/module-design.md` is worth its own challenge — apply the deletion test to each proposed module and ask what its interface hides. Raise gaps as questions, not verdicts, and keep grilling everything the handbook has nothing to say about.

### Challenge against the glossary

When the user uses a term that conflicts with the existing language in `CONTEXT.md`, call it out immediately. "Your glossary defines 'cancellation' as X, but you seem to mean Y — which is it?"

When the plan goes against a line in `docs/rulings.md`, name it and ask whether it is being reversed.

### Sharpen fuzzy language

When the user uses vague or overloaded terms, propose a precise canonical term. "You're saying 'account' — do you mean the Customer or the User? Those are different things."

### Discuss concrete scenarios

When domain relationships are being discussed, stress-test them with specific scenarios. Invent scenarios that probe edge cases and force the user to be precise about the boundaries between concepts.

### Cross-reference with code

When the user states how something works, check whether the code agrees. If you find a contradiction, surface it: "Your code cancels entire Orders, but you just said partial cancellation is possible — which is right?"

### Update CONTEXT.md inline

When a term is resolved, propose its `CONTEXT.md` entry to the human right there and write it on their yes. Don't batch these up. Write it in the shape the repo's `docs/agents/domain.md` gives under "The vocabulary"; [CONTEXT-FORMAT.md](./CONTEXT-FORMAT.md) says how to choose and word a term.

### Offer ADRs sparingly

Offer an ADR only for a ruling that passes the ADR test in the repo's `docs/agents/domain.md` (the `docs/adr/` row of its table of files). If it fails any part of that test, skip it. Write the file in the shape that document gives under "ADRs"; [ADR-FORMAT.md](./ADR-FORMAT.md) says more on when to offer one, and what qualifies.

### Rulings that don't earn an ADR

A ruling the user made that fails the ADR test is still a ruling. When later work across the repo must follow it, offer it as a line for `docs/rulings.md` right there, and write it on their yes, in the shape the repo's `docs/agents/domain.md` gives under "Rulings". Offer these as sparingly as ADRs.

A decision that settles only this piece of work is not a ruling, and gets no line in that file. It goes on the ticket if the work has one. A grill usually has none yet: it then goes into the requirements document and onto the tickets when they are written. The session wrap-up offered once the tickets are published catches a ruling that slipped through.

</supporting-info>
