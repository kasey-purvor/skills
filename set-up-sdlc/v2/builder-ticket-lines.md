# The builder's lines on briefs and tickets

A library entry for version 2 of the setup. Agreed with Kasey on 25 November 2026, and corrected on 25 and 26 November after two checks against the builder definition. Not yet applied.

- **Goes in:** the builder's agent definition, among its working rules.
- **The idea:** the brief only points, and the ticket specifies. A builder reads its tickets itself, so the handbook chapters reach it from the ticket's `Standards:` line and not through a brief that may leave them out.
- **What follows for briefs:** there is no general section on how to brief, and nothing on one-off subagents. `AGENTS.md` may mention briefs but need not list what one holds. Each review skill goes on saying what its own brief carries.
- **What it replaces in the builder definition:**
  - the sentence listing what the brief names;
  - the clause about chapters named in the brief, and the sentence after it about a subject the brief did not name;
  - the line about reading comments;
  - the first sentence of the line that begins "Work from the ticket and the brief";
  - the whole line on ticket status and evidence, which the tickets section of `AGENTS.md` covers;
  - the contradicting sentence on evidence further down.
- **What stays in the builder definition:** the rest of the line that begins "Work from the ticket and the brief". It says the builder need not ask before starting, what to do where the ticket leaves a choice open, and when to stop. The line that lets a builder commit or push only when the brief carries Kasey's authorisation also stays; the first line below names that authorisation, so the two agree.
- **What else changes with it:** the builder definition and `AGENTS.md` both say an architecture decision record (ADR) change's exact wording comes "in the brief". The domain document says it comes on a ticket or plan Kasey approved. Both change to match the domain document. Kasey has not yet confirmed this one.
- **The ticket reviewer.** Kasey ruled in outline on 26 November that it takes its handbook chapters from the ticket too. Its procedure file, three lines of the `review-code-change` skill's coordinator file, and two rows of the Subagents table in `AGENTS.md` change together. The exact wording is confirmed when they land.
- **Tested on 26 November.** Six builders ran under three wordings of the chapters line. All six read the chapters in full before writing code, so the plain wording below is enough for that. A stricter wording had one effect: the report said which rule from each chapter shaped the build. Whether to require that is open.
- **Dropped on 26 November:** a line on what to do when the brief and a ticket disagree. A sample of past sessions found no case of it.

## The lines

```markdown
- Your brief points; the ticket specifies. The brief names your tickets, your worktree and branch, the order to build in, where to stop, and what the human has authorised (committing, pushing). What to build comes from each ticket: read its description and its comments (`get_issue` and `list_comments`).
- Read the handbook chapters on each ticket's `Standards:` line, and any your brief names, each in full, before you write code. If the work touches a subject they do not cover, or a ticket has no such line, use the handbook's router to find the chapter, read it too, and say so in your report.
- Where there is no ticket, the brief is the specification.
```
