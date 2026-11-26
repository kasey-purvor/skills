# The tickets section of a repo's `AGENTS.md`

A library entry for version 2 of the setup. This file is a draft of wording. It is not a place where tickets are filed: tickets are filed in Linear.

Kasey agreed the first form of the section on 25 November 2026. That form, word for word, is in a comment on DEV-18. The text below was revised on 26 November, and again later that day to match his rulings on the revised rows. He approved it on 26 November, and it went into Org Assist's `AGENTS.md` that day in pull request 22, with Org Assist's values in the slots (DEV-18).

- **Goes in:** the repo's `AGENTS.md`, under "How work is done".
- **Slots a repo fills in:** its Linear team and prefix, and what its nearest thing to production is. They are in angle brackets below, holding Org Assist's values.
- **Why it lives there:** every agent and subagent has `AGENTS.md`, always. The `linear` skill is loaded by choice, so it cannot be the place that says who may change a ticket. `linear` keeps only how the tool works.
- **What it replaces in `AGENTS.md`** (Org Assist's line numbers on 26 November): the short tickets paragraph (line 84), and most of line 54, about a builder moving its tickets. It was drafted to replace the "Decisions" house rule (line 19) as well. Kasey chose to keep that rule on 26 November, so in Org Assist the rule is in the house rules and in the table below.
- **What it does not replace:** line 52, which tells the sender to name the handbook topics in every brief. Kasey ruled on 26 November that briefs go on naming them, as well as the ticket carrying them: "We purposefully did that so there's duplication."
- **What it replaces elsewhere:** the "who" in the `linear` skill's status table, and that skill's rules on recording decisions and posting evidence; the copies in `stream`, `session-wrap-up`, `grill-with-docs`, `handoff`, `to-issues`, the reviewer files, `verify-frontend-change`, the builder definition and the code reviewer's definition.
- **What stays in `linear`:** that tool's own conventions. Only a human sets the kickback labels and the priority. A ticket an agent creates goes into Backlog, labelled `ai-added` and assigned to the person the agent works for. Todo is set at pickup. A pull request names the ticket it closes, and the ticket carries the pull request's number.
- **What must change in other files, not just go:** the `linear` skill's meanings for the statuses; its line telling the sender to pass a ticket's description and comments in the brief; its line letting an agent handle In Review; and the verifier's skill, which lets a verifier post evidence when assigned and does not yet tell it to read the ticket.
- **What changed after he agreed the first form, and where each change comes from:**
  - **What In Review and Done mean.** His ruling, 26 November: "in review, happens when we are deployed to the nearest thing to production, and then only once it's tested there does it go to done." In Org Assist the nearest thing to production is the developer's machine for now, so In Review starts when the pull request merges.
  - **The agent makes every status move.** His ruling, 26 November: "we don't rely on linear for status moving, necessarily, and we put the instructions there for the agent anyway, so it's belt and braces." Linear's own settings are left for later (DEV-36).
  - **Who reads the ticket.** The builder, the ticket reviewer and the verifier. The bug hunter reads only the code. His ruling on the verifier, 26 November: "of course the verifier should be looking at the ... ticket."
  - **A row for a new ticket.** His ruling, 26 November: "Sub-agents never file tickets. They report back and the main agent does the editing." A builder still moves its own ticket to In Progress and records its decisions and test evidence on it; he confirmed that reading.
  - **A row for the review posted as a comment.** His ruling, 26 November: "If it's a PR, the main agent does it."
  - **A sentence for a ticket that has no pull request, and for a stream's parent ticket.** He kept it on 26 November: "OK, keep it."
- **Two words.** "Decision" is the word for what goes on a ticket: a point in the work that the ticket does not settle. The file of his lasting rulings is to be renamed `docs/rulings.md` (DEV-37).

## The section

```markdown
### Tickets

Product work always has a ticket. Changes to agent tooling (skills, this file, hooks) have none. This repo's tickets are in the Linear team **<OrgAssist>**, prefix **<ORG>**. For how to do anything on a ticket, load the `linear` skill.

The ticket is the specification. Whoever builds it, and the reviewer who checks the work against it, reads its description, its comments and the handbook topics on its `Standards:` line. The verifier reads the ticket too. A change of plan goes on the ticket, not into a brief. Work with no ticket takes its specification from the brief.

A ticket's status says where its work is:

- **In Progress:** everything up to <the merge>, including local testing, the reviews and the pull request.
- **In Review:** deployed to the nearest thing to production, and waiting to be tested there. <Here that is your own machine, so In Review starts when the pull request merges.>
- **Done:** tested there<, by running the app and using it>.

| What changes on a ticket | Who | When |
| --- | --- | --- |
| A new ticket | You. One from a review finding only on the human's yes. A subagent never files one | |
| It starts, or it is cancelled | You, only on the human's say | |
| In Progress | Whoever builds it: you or the builder | When work starts |
| In Review | You | <When the pull request merges> |
| Done | You | After the final proof |
| A decision, change of scope or blocker | Whoever meets it | At that moment, and before any handoff |
| Test evidence | Whoever built it | When the ticket's work is finished |
| The review, posted as a comment | You | When the reviewers report |
| The final proof | You | <After the merge, from the running app> |

A ticket with no pull request, such as a spike, is Done when what it asked for is recorded on it. A stream's parent ticket follows the `stream` skill.

A reviewer or a verifier changes nothing on a ticket. It reports to you.
```
