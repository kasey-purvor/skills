# The builder's lines on briefs and tickets

A library entry for version 2 of the setup. Agreed with Kasey on 25 November 2026, and corrected on 25 and 26 November after two checks against the builder definition. Its notes were corrected again later on 26 November, after he ruled that briefs go on naming the handbook topics. Applied on 27 November 2026 (DEV-20). He was shown the three lines again, word for word, and said: "OK, yeah, those three things are OK."

- **Goes in:** the builder's agent definition, among its working rules.
- **The idea:** the brief points, and the ticket specifies. A builder reads its tickets itself, so the handbook topics reach it twice: from the ticket's `Standards:` line, and from the brief. The overlap is on purpose. Kasey, 26 November, on briefs naming them as well: "We purposefully did that so there's duplication."
- **What follows for briefs:** there is no general section on how to brief, and nothing on one-off subagents. `AGENTS.md` keeps its one line telling the sender to name the handbook topics in every brief to a builder or a ticket reviewer. Each review skill goes on saying what its own brief carries.
- **What it replaces in the builder definition:**
  - the sentence listing what the brief names;
  - the clause about the handbook topics named in the brief, and the sentence after it about a subject the brief did not name;
  - the line about reading comments;
  - the first sentence of the line that begins "Work from the ticket and the brief";
  - the whole line on ticket status and evidence, which the tickets section of `AGENTS.md` covers;
  - the contradicting sentence on evidence further down.
- **What stays in the builder definition:** the rest of the line that begins "Work from the ticket and the brief". It says the builder need not ask before starting, what to do where the ticket leaves a choice open, and when to stop. The line that lets a builder commit or push only when the brief carries Kasey's authorisation also stays; the first line below names that authorisation, so the two agree.
- **What else changes with it:** the builder definition and `AGENTS.md` both say an architecture decision record (ADR) change's exact wording comes "in the brief". The domain document says it comes on a ticket or plan Kasey approved. Both change to match the domain document. His words, 25 November: "apart from ADRs when they've been previously approved by a plan". `AGENTS.md` was reworded on 26 November. In the builder definition the clause went on 27 November with the ban it sat in, which was a copy of `AGENTS.md`.
- **The ticket reviewer.** Kasey ruled in outline on 26 November that it reads the handbook topics on the ticket's `Standards:` line too, as well as those its brief names. Its procedure file changes. The three lines of the `review-code-change` skill's coordinator file that tell the sender to name the topics stay, and so do the two rows of the Subagents table in `AGENTS.md`. The wording landed on 27 November (DEV-21), after he saw it: "Yeah, that all looks good." It is the second line below, with "before you read the change" in place of "before you write code". In a dry run that day, a ticket reviewer whose brief named no topic read both topics on the ticket's `Standards:` line whole before it looked at the change.
- **Tested on 26 November.** Six builders ran under three wordings of the line on handbook topics. All six read the topics in full before writing code, so the plain wording below is enough for that. A stricter wording had one effect: the report said which rule from each topic shaped the build. Whether to require that is open (DEV-26).
- **Dropped on 26 November:** a line on what to do when the brief and a ticket disagree. A sample of past sessions found no case of it.
- **One word changed on 26 November:** the lines below said "chapters" for the handbook's files. They now say "topics", which is Kasey's word for them (DEV-34).
- **In place since 27 November.** The builder definition went from 1,313 words to 893. With the six replacements above, the lines that only repeated `AGENTS.md` came out, and its three later sections were folded into its rules. DEV-20 lists each line and what covers it.
- **The third line repeats `AGENTS.md`.** "Where there is no ticket, the brief is the specification" is also in the tickets section, which gained "Work with no ticket takes its specification from the brief" after these lines were agreed. He was told on 27 November and kept all three.
- **Proved on 27 November.** One builder, spawned with a name from a session started after the edit, built a throwaway ticket. It read the ticket's description and comments, and the topics on the `Standards:` line and in its brief, each whole, before any code. It moved its ticket to In Progress, recorded its decisions and its test evidence on it and ran the full local check, although its definition no longer tells it to do any of those: `AGENTS.md` does. It committed, as its brief allowed, and pushed nothing.
- **An edited definition reaches only sessions started after the edit.** A session that was already running handed its new builder the definition, and the `AGENTS.md`, that it had loaded earlier.

## The lines

```markdown
- Your brief points; the ticket specifies. The brief names your tickets, your worktree and branch, the order to build in, where to stop, and what the human has authorised (committing, pushing). What to build comes from each ticket: read its description and its comments (`get_issue` and `list_comments`).
- Read the handbook topics on each ticket's `Standards:` line, and any your brief names, each in full, before you write code. If the work touches a subject they do not cover, or a ticket has no such line, use the handbook's router to find the topic, read it too, and say so in your report.
- Where there is no ticket, the brief is the specification.
```
