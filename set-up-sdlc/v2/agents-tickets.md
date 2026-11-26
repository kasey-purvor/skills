# The tickets section of a repo's `AGENTS.md`

A library entry for version 2 of the setup. Kasey agreed the first form of it on 25 November 2026. It was revised on 26 November to match his ruling that day on what the statuses mean, and after a cold read of the design. He has not seen the revised rows: they need his yes, with the rest, when the section lands. It is not yet in any repo.

- **Goes in:** the repo's `AGENTS.md`, under "How work is done".
- **Slots a repo fills in:** its Linear team and prefix, and where a ticket is proved. They are in angle brackets below, holding Org Assist's values.
- **Why it lives there:** every agent and subagent has `AGENTS.md`, always. The `linear` skill is loaded by choice, so it cannot be the place that says who may change a ticket. `linear` keeps only how the tool works.
- **What it replaces in `AGENTS.md`** (Org Assist's line numbers on 26 November): the short tickets paragraph (line 84), the "Decisions" house rule (line 19), the line telling the sender to name the handbook chapters in every brief (line 52), and most of line 54, about a builder moving its tickets.
- **What it replaces elsewhere:** the "who" in the `linear` skill's status table, and that skill's rules on recording decisions and posting evidence; the copies in `stream`, `session-wrap-up`, `grill-with-docs`, `handoff`, `to-issues`, the reviewer files, `verify-frontend-change`, the builder definition and the code reviewer's definition.
- **What stays in `linear`:** that tool's own conventions. Only a human sets the kickback labels and the priority. A ticket an agent creates goes into Backlog, labelled `ai-added` and assigned to the person the agent works for. Todo is set at pickup. A pull request names the ticket it closes, and the ticket carries the pull request's number.
- **What must change in other files, not just go:** the `linear` skill's meanings for the statuses; its line telling the sender to pass a ticket's description and comments in the brief; its line letting an agent handle In Review; and the verifier's skill letting a verifier post evidence when assigned.
- **Changed on 26 November:**
  - The status rows. In Review now means merged, Linear sets it, and Done follows the proof.
  - Who reads the handbook chapters: the builder and the ticket reviewer, not every reviewer. The bug hunter reads only the code, and the verifier chooses its own chapters.
  - A line for a ticket that has no pull request.
  - A line for when Linear is slow to move a merged ticket.
  - Rows for a new ticket and for the review posted as a comment, which nothing else covered.

## The section

```markdown
### Tickets

Product work always has a ticket. Changes to agent tooling (skills, this file, hooks) have none. This repo's tickets are in the Linear team **<OrgAssist>**, prefix **<ORG>**. For how to do anything on a ticket, load the `linear` skill.

The ticket is the specification. Whoever builds it, and the reviewer who checks the work against it, reads its description, its comments and the handbook chapters on its `Standards:` line. A change of plan goes on the ticket, not into a brief. Work with no ticket takes its specification from the brief.

A ticket's status says where its work is:

- **In Progress:** everything up to the merge, including local testing, the reviews and the pull request.
- **In Review:** merged, and waiting to be proved <on your machine, by running the app and using it>.
- **Done:** proved there.

| What changes on a ticket | Who | When |
| --- | --- | --- |
| A new ticket | You. One from a review finding only on the human's yes. A subagent never files one | |
| It starts, or it is cancelled | You, only on the human's say | |
| In Progress | Whoever builds it: you or the builder | When work starts |
| In Review | Linear, by itself | When the pull request merges |
| Done | You | After the final proof |
| A decision, change of scope or blocker | Whoever meets it | At that moment, and before any handoff |
| Test evidence | Whoever built it | When the ticket's work is finished |
| The review, posted as a comment | You | When the reviewers report |
| The final proof | You | After the merge |

If Linear has not moved a merged ticket to In Review within a few minutes, move it yourself. A ticket with no pull request, such as a spike, is Done when what it asked for is recorded on it. A stream's parent ticket follows the `stream` skill.

A reviewer or a verifier changes nothing on a ticket. It reports to you.
```
