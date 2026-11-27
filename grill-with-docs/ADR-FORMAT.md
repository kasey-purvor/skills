# ADRs: when to offer one

How an ADR file is named and written is in the repo's `docs/agents/domain.md`, under "ADRs". If that document gives no shape for the file, it is older than the setup skill's copy: tell the human, and suggest bringing it up to date, before you write one.

Setup creates the `docs/adr/` directory. If it is missing, tell the human; do not create it.

## When to offer an ADR

Offer one only for a ruling that passes the ADR test in the repo's `docs/agents/domain.md` (the `docs/adr/` row of its table of files). Every part of that test must hold. If the ruling is easy to reverse, skip it: you will just reverse it. If it is not surprising, nobody will wonder why. If there was no real alternative, there is nothing to record beyond "we did the obvious thing."

### What qualifies

- **Architectural shape.** "We're using a monorepo." "The write model is event-sourced, the read model is projected into Postgres."
- **Integration patterns between contexts.** "Ordering and Billing communicate via domain events, not synchronous HTTP."
- **Technology choices that carry lock-in.** Database, message bus, auth provider, deployment target. Not every library — just the ones that would take a quarter to swap out.
- **Boundary and scope rulings.** "Customer data is owned by the Customer context; other contexts reference it by ID only." The explicit no-s are as valuable as the yes-s.
- **Deliberate deviations from the obvious path.** "We're using manual SQL instead of an ORM because X." Anything where a reasonable reader would assume the opposite. These stop the next engineer from "fixing" something that was deliberate.
- **Constraints not visible in the code.** "We can't use AWS because of compliance requirements." "Response times must be under 200ms because of the partner API contract."
- **Rejected alternatives when the rejection is non-obvious.** If you considered GraphQL and picked REST for subtle reasons, record it — otherwise someone will suggest GraphQL again in six months.
