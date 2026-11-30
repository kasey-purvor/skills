---
name: linear
description: Operational conventions for the Linear workspace — label scheme, statuses, common MCP recipes, and known gotchas. Use when creating, updating, commenting on, or closing Linear issues, or running any `mcp__plugin_linear_linear__*` tool.
---

# Linear

Day-to-day operational skill for the team's Linear workspace. Loaded on any Linear MCP operation.

**The workspace is organized `team = product`, and a `project` groups a team's tickets.** Each repo maps to exactly one product **team** (`repo = team` — a fixed, one-time binding); a **project** is an epic or a standing area of work within that team (see *Projects*). Team name + issue prefix are per-repo — read them from the repo's agent instructions. Examples below use `CLO-123` illustratively.

**Who may change what on a ticket, and when, is not in this skill.** It is in the repo's `AGENTS.md`, under Tickets. This skill holds how the Linear tools work, and the workspace's own conventions.

## Cheat sheet

### Statuses (in workflow order)

| Status | Category | When |
|---|---|---|
| Triage | triage | Native landing for externally-filed issues; agents create into Backlog |
| Backlog | backlog | Where agent-created tickets land (scoped or not), and wait to be started |
| Todo | unstarted | Greenlit to start — momentary; agent sets it at pickup, then starts |
| In Progress | started | Everything before In Review: the build, local testing, the reviews and the pull request |
| In Review | started | Deployed to the nearest thing to production, and waiting to be tested there. The repo's `AGENTS.md` says which environment that is |
| Done | completed | Tested there |
| Canceled | canceled | Won't do |
| Duplicate | duplicate | Auto-applied when `duplicateOf` is set |

### Labels (4 mutex groups + 4 free-floating)

| Group | Values |
|---|---|
| `type/*` | `bug`, `chore`, `feature`, `refactor`, `spike` |
| `quality/*` | `drive-by`, `scoped`, `audited` — spec maturity; `audited` = passed the pre-work re-audit |
| `blocked/*` | `needs-decision`, `needs-info`, `blocked-by-work` |
| `kickback/*` | `for-ben`, `for-kasey` — **human-only; agents never set these** (attention hand-off between colleagues) |
| `security` | free-floating; security-sensitive code or behaviour |
| `ai-added` | free-floating; ticket was created by an AI agent |
| `review` | free-floating; the ticket came from a code review, whatever its size (see the `review-code-change` skill) |
| `stream` | free-floating; marks a stream ticket, the parent ticket that records a stream (see the `stream` skill) |

Mutex = mutually exclusive within a group: Linear refuses a second value while the first is on the ticket, so swap them in one call (see *Update labels*). All labels live at **workspace level** — never pass `teamId`.

**`review` and `stream` are not in every workspace yet.** `review` is the old `nit` label renamed; the personal workspace has both labels. In a workspace where `list_issue_labels` shows `nit` and no `review`, apply `nit` in its place, and do not rename or create labels there: tell the human instead.

Priority is the **native Linear Priority field**, set by humans only. It is deliberately absent from this skill; agents never set or reason about it.

## Conventions

1. **One label per group max** — mutex is enforced.
2. **Free-floating labels (`security`, `ai-added`, `review`, `stream`) apply alongside group labels** — they don't belong to any mutex group.
3. **Comment before state change** — when moving to Done/Canceled, post a `save_comment` rationale *first*, then the `save_issue` state change.
4. **Set `duplicateOf` — don't also set state.** Linear auto-transitions to Duplicate.
5. **Spec changes edit the description, not comments.** Mid-flight enrichment, scope changes, AC amendments, and deviations all amend the description in place; a one-line breadcrumb comment can point at the change. The description is what every downstream reader sees — spec content kept only in comments is invisible to them. For what comments *are* for, see *Reading a ticket for action* below.
6. **`quality/*` signals spec maturity, not schedule.** `drive-by` = an unscoped dump; `scoped` = has a real spec (see *Ticket body*); `audited` = re-audited and ready to pick up. It does **not** gate status — every ticket lands in Backlog regardless of `quality/*`.
7. **`kickback/*` is human-only.** Agents never set or remove it — and must preserve it when updating other labels: `addLabels` and `removeLabels` leave it alone, while `labels` replaces the whole set (see recipes).
8. **Agents label their own tickets `ai-added`.** Any ticket an agent creates gets the free-floating `ai-added` label.
9. **Every ticket homes in its team; homing in a project is the strong default.** The team is mandatory — it's simply where the ticket lives. Beyond that, **strongly prefer** the project whose area the ticket touches — the view across projects is how work is navigated, and there is deliberately no junk-drawer project. **Exceptions, by judgment (not a hard gate):** a `quality/drive-by` ticket (too raw to know its project) and a `review` ticket not clearly tied to any project may sit projectless — home them once scoped / once the owning project is clear. Review tickets usually *do* spring from a project; place them there when they do. A **stream ticket** (label `stream`) is always projectless, because a stream may cross projects. A *scoped* ticket with no obvious project → ask, don't invent a holding project.
10. **Agent-created tickets are assigned to the operating human.** Pass `assignee: "me"` on creation — the MCP session is signed in as its human, so `"me"` resolves to Kasey on Kasey's machines and Ben on Ben's, with nothing hardcoded. Override only when explicitly told the ticket is for the other person (email works: `ben.ward@` / `kasey.purvor@thecloudassist.com`). Assignment is ownership, not attention — `kickback/*` (human-only) remains the attention hand-off.

## Status lifecycle

Who moves a ticket to which status, and when, is in the repo's `AGENTS.md`, under Tickets. What is left here is Linear's own:

- **A ticket an agent creates goes into Backlog**, whatever its `quality/*` label (Convention #6). Pass `state: "Backlog"` explicitly on create — a projectless ticket (e.g. a `drive-by`) would otherwise default to Triage natively (gotcha #24).
- **Todo is a momentary green-light, not a staging queue** — set at pickup, the instant before starting; never ahead-of-time grooming.
- **Comment first** when moving a ticket to Done or Canceled (Convention #3).

## A ticket and its pull request

Four rules that hold in every repo:

- **Re-audit a ticket before starting it, even one that looks ready.** Check it against *Ticket body*, fix the description in place, then mark it `quality/audited`.
- **The pull request names every ticket it closes (`Closes <ID>`), and each ticket carries the pull request number.**
- **Evidence that the work did what it claimed goes on the ticket as a comment**, with definitive proof also in the description; for example screenshots for a visible change, test output or a command's result for anything else. Upload files with the recipes below; never commit them to the repo.
- **A change of scope amends the description (Convention #5). A decision or a blocker is a comment.**

## Review findings

What happens to a code-review finding (fix it, drop it, or suggest a ticket) is behaviour, and it lives in the **`review-code-change` skill** (`review-findings.md`). Load that skill when a review produces findings. The only Linear mechanics are: a ticket that came from a review carries the `review` label, and a security finding's ticket carries `security`.

## Projects

- **A project is one of two kinds, and its description says which.** An *epic* is an outcome with an end, and it is closed when that outcome is delivered. A *standing project* is an area of work with no end, such as a part of the product or the agent tooling. It is never closed, and it has no end to state. Neither is a catch-all. If a project's description does not say which it is, ask the human before closing it or writing an end into it.
- **Agents may open and close an epic.** Opening one is a planning-boundary act — do it deliberately for a real outcome, not a catch-all and not reflexively mid-session. Closing = marking the epic Completed (or Canceled) when its outcome is delivered. This is a *permission*, not a chore: no completion-hygiene obligation, and the human can open and close projects too. A standing project is opened only on the human's word, and an agent never closes one. (Who may change a ticket's status is in the repo's `AGENTS.md`.)
- **Home every ticket in the project whose area it touches** — review findings and post-completion bugs included (a finished epic still homes its trailing work). Strong default, not an absolute — see Convention #9 for the `drive-by`, loosely-related-`review` and stream-ticket exceptions. No obvious project for a scoped ticket → ask (Convention #9); never create a holding project.

## Sub-issues (parent/child)

A **project** groups many *independent* tickets, toward one outcome or within one area. A **parent/sub-issue** link is different: it's for *one* body of work big enough to coordinate as children — a tracking issue whose sub-issues are its slices, or a ticket that splits mid-flight. Reach for sub-issues only on genuinely complex, multi-slice work; most tickets need just team + project + labels, not a hierarchy.

- Set on create/update via `save_issue({ parentId: "CLO-100" })` (`null` removes it); read children with `list_issues({ parentId })`. Both verified 2026-07-20.
- A sub-issue keeps its own team, project, labels, and state; a parent and its children normally share the same project.
- The exception is a **stream ticket** (label `stream`, see the `stream` skill): it has no project, and its sub-issues may sit in several different projects.

## Reading a ticket for action

`get_issue` does NOT return comments. Anyone reading a ticket programmatically to take action (audit, implement, review, dispatch a subagent) MUST call `list_comments({issueId})` alongside `get_issue`. For tickets with linked work, pass `includeRelations: true` to `get_issue` as well. Treat "reading a Linear issue" as at minimum two API calls — description plus discussion — never one.

**Legitimate things comments contain** (and that downstream readers therefore need):

- Implementer follow-up sweeps documenting scope-deferral decisions (e.g., "ran a value-level grep, found X / Y / Z, deferred them because…")
- Code-review findings
- Blocker discussions (paired with a `blocked/*` label per *Blocked & kickback*)
- Status updates ("implementation complete, awaiting review", "shipped in #142")
- Post-merge notes (verification on staging, follow-up surprises)
- Threaded discussion among reviewers

**What does NOT belong in comments** — see Convention #5:

- Enrichment of a thin spec into a scoped/audited spec — edits the description.
- Scope changes, AC additions/removals, constraint changes — edit the description.
- Spec deviations discovered during implementation — amend the description, then leave a breadcrumb comment if helpful.

## Ticket body

The standard shape for a well-formed ticket. A ticket earns `quality/scoped` once it carries this; `quality/audited` after the pre-work re-audit.

<ticket-body-template>

## TL;DR
Plain-English, jargon-free — what this ticket is and why, in 2–3 sentences a non-technical reader could follow. The structured spec below is for whoever implements it.

## Goal
One sentence: what user-visible behavior changes and why.

## Scope
- In: what this issue covers
- Out / Non-goals: what it explicitly does not

## Acceptance criteria (AC)
- [ ] Binary checkboxes — each independently verifiable
- [ ] Avoid soft criteria like "should be fast" or "code should be clean"

## Verification
How to prove it works. Exact command, URL, or observable result — never "make sure it works."

Standards: <the `dev-standards-handbook` topics this ticket's work touches, by name, chosen with the handbook's router; `none` if no topic applies>

</ticket-body-template>

**File paths and code snippets stay out of the body** — they go stale fast. Exception: prototype snippets that encode a decision more precisely than prose can (state machine, schema, type shape).

**Time estimates and file-count limits are guidance, never rules.** They are useful signals about whether an issue is well-sized; they are not targets the implementation must hit. If an issue feels too big, decompose it; too small, merge it.

**Retrofitting a thin existing ticket?** Same template — fill it into the description in place (Convention #5).

## Blocked & kickback

When work is blocked, apply the relevant `blocked/*` label (`needs-decision` / `needs-info` / `blocked-by-work`) with a comment explaining the blocker; leave the issue in its current state. To resume: resolve the blocker, remove the `blocked/*` label.

```
save_comment({ issueId: "CLO-123", body: "Blocked on: <specific question/decision>" })
save_issue({ id: "CLO-123", addLabels: ["needs-decision"] })
// to resume, once the blocker is resolved
save_issue({ id: "CLO-123", removeLabels: ["needs-decision"] })
```

**Kickback is the human hand-off, not a blocker signal.** A human applies `kickback/for-ben` or `kickback/for-kasey` to grab that colleague's attention — for information, a review, or a decision. Agents never set it, and preserve it on label updates.

## Common recipes

### Create
```
save_issue({ team: "<team>", title, description, project: "<project>", labels: ["feature", "scoped", "ai-added"], assignee: "me", state: "Backlog" })
```
**Labels are sent as bare names** (`feature`, `scoped`) — the group is determined by each label's own `parent` field in Linear, not by passing a compound string like `"type/feature"`.

### Update labels (add or remove — never resend the set)
`addLabels` and `removeLabels` change only the labels they name; every other label on the ticket stays:
```
save_issue({ id: "CLO-123", addLabels: ["security"] })
save_issue({ id: "CLO-123", removeLabels: ["needs-info"] })
save_issue({ id: "CLO-123", removeLabels: ["scoped"], addLabels: ["audited"] })   // swap within a mutex group, in one call
```
Linear refuses a second label from a mutex group while the first is still on the ticket (HTTP 400: "Only one label in a group can be applied to an issue"), so a swap removes the old value and adds the new one in the same call. `labels` replaces the whole set and drops whatever is left out, a human's `kickback/*` label included: keep it for create. Tried 2026-11-26.

### Close
```
save_comment({ issueId: "CLO-123", body: "Shipped in #142. Verified on staging." })
save_issue({ id: "CLO-123", state: "Done" })  // or "Canceled"
```

### Mark duplicate
```
save_issue({ id: "CLO-123", duplicateOf: "CLO-90" })  // state auto-becomes Duplicate
```
This also deletes the ticket's other links, and clearing `duplicateOf` does not bring them back (gotcha #7): read them first, and add any that still matter to the surviving ticket.

### Add a milestone, then attach an issue
```
save_milestone({ project: "Project Name", name: "M1", targetDate: "2026-06-15" })
save_issue({ id: "CLO-123", milestone: "M1" })   // accepts name OR id
```
The reply shapes are gotchas #34 (`save_milestone`) and #32 (`projectMilestone` on the issue).

### Create a document (5 possible parents)
```
save_document({ title: "Spec", project: "Project Name", content: "# Spec\n..." })
save_document({ title: "Notes", issue: "CLO-123", content: "..." })
save_document({ title: "Team notes", team: "Team Name", content: "..." })
save_document({ id: docId, content: "Updated..." })   // update: replaces the whole page
save_document({ id: docId, patch: [{ op: "append", text: "\n- new line" }] })   // update: partial edit
```
At most one parent: `project`, `issue`, `initiative`, `cycle`, or `team`; with none, pass `private: true` and the document is created in the signed-in user's private space (from the tool's description, 2026-11-26; not tried). `content` is rewritten on save — bare issue refs (`CLO-123`) become issue-mention markup. Prefer `patch` (`replace`, `insert_before`, `insert_after`, `prepend`, `append`, `replace_range`) on a page other agents also write, taking each anchor from a fresh `get_document` (gotcha #4). Find a team's documents with `list_documents({ teamId })`. Whether to create a document at all is the `stream` skill's rule, not this one's.

### Project status updates
```
get_status_updates({ type: "project", project: "Project Name", limit: 3, orderBy: "createdAt" })   // newest first
save_status_update({ type: "project", project: "Project Name", body: "..." })
```
`health` (`onTrack` | `atRisk` | `offTrack`) is optional on save; leave it out to say nothing about health. Pass `id` to edit an existing update. Parameters checked against the live schema 2026-10-02; no update has been posted through it yet. When to post one is the `stream` skill's rule.

### Upload a file attachment (2-phase, preferred)
```
prep = prepare_attachment_upload({ issue, filename, contentType, size })
// PUT raw bytes to prep.uploadRequest.url with prep.uploadRequest.headers VERBATIM (60s expiry!)
create_attachment_from_upload({ issue, assetUrl: prep.assetUrl, title: filename })
```
The `prep.finalize` field literally returns the next tool name + pre-filled inputs. Use the deprecated `create_attachment` (base64 body) only for tiny files — it consumes agent context.

### Embed an image inline in a description (renders in-line, not just a panel attachment)

For **visual evidence** (screenshots, diagrams, before/after), put the image *in the description body*, where it is seen at a glance. Supplementary files (logs, larger artifacts) go in the attachments panel, and headline proof in both.
```
prep = prepare_file_upload({ filename, contentType, size })   // attaches nothing to the ticket (tried 2026-11-27)
// PUT raw bytes to prep.uploadRequest.url with prep.uploadRequest.headers VERBATIM (60s expiry!)
save_issue({ id: "CLO-123",
  patch: [{ op: "append", text: "\n\n## Verification evidence\n\n![alt text](" + prep.assetUrl + ")" }] })
```
- **`![alt](url)` is an image; `[alt](url)` is a link** — the leading `!` is what makes it render inline.
- **One upload, two homes.** For headline proof, upload with `prepare_attachment_upload({ issue, … })` instead: its `assetUrl` serves both the description and `create_attachment_from_upload`, which adds the panel row.
- **Add to a description with `patch`** (`append`, `prepend`, `replace`, `insert_before`, `insert_after`, `replace_range`; all tried 2026-11-27), which leaves the rest of it alone; passing `description` replaces the whole of it. Keep real newlines, and take each anchor from a fresh `get_issue` (gotcha #4).
- **Only a Linear upload survives** in a description; an image from another website is dropped without a word (gotcha #14).
- **It reads back as a `<linear-image>` tag** holding a signed link, not as `![]()`. To view it, see gotcha #13; after a later `patch`, the link may have expired (gotcha #15).
- **Reusing an `assetUrl` on another ticket** worked in a comment (2026-11-27); in a description it was not tried.

### Threaded comment reply
```
save_comment({ parentId: rootCommentId, body: "Reply..." })   // no issueId needed
```
Replies inherit the root's entity automatically. Always pass the root's id: threads are one level deep (gotcha #10). `list_comments` returns the thread flat, newest first (gotcha #12); `parentId` encodes nesting.

## What the Linear tools cannot do

The session's own tool list is always current, so this skill does not repeat it. What it lacks, checked against the 78 tools live on 2026-11-27:

- **No delete and no archive** for an issue, a project, a document or a milestone. Cancel an issue or a project instead. A label is retired, not deleted (`retire_issue_label`; `restore_issue_label` undoes it). No tool deletes an uploaded file: `delete_attachment` removes only its link.
- **No create or change** for statuses, cycles, teams, users or a team's settings, such as what a merge does to a ticket. Linear's own API can change those.

## Known gotchas

Each was tried on 2026-11-27 unless marked *(description)*, read from the tool's own description, or *(not re-checked)*.

### Reading a ticket
1. **`get_issue` leaves out comments, relations and sub-issues** (see *Reading a ticket for action*). A non-empty `fields` overrides `includeRelations`, so name `"relations"` in it. Sub-issues: `list_issues({ parentId })`.
2. **`list_issues` cuts each description at about 500 characters.** Fetch it with `get_issue` before acting on it.

### Finding tickets
3. **`list_issues` `query` is not a reliable search**: a nonsense query returned tickets, and two new tickets were still missing nine minutes later. To check whether a ticket exists, filter by team, label, state or creator and read the titles.

### Editing a description
4. **Linear rewrites a description on save**: `- item` → `* item`, `| --- |` → `| -- |`, a bare `CLO-123` → `<issue id="…" label="CLO-123" href="…" />`, `![alt](url)` → a `<linear-image>` tag. Take each `patch` anchor from a fresh `get_issue`, never from the text you sent; tags written back exactly as read save cleanly. Comments are stored as sent. Documents show the same tags; `@displayName` handling is *(not re-checked)*.

### Links and duplicates
5. **Writing another ticket's id in a description or a comment links the two as related**, and removing the mention leaves the link. Remove it with `removeRelatedTo`.
6. **Two tickets hold only one relation.** Adding `blocks` or `blockedBy` silently replaces a `relatedTo` between them, despite "append-only".
7. **`duplicateOf` does more than set Duplicate and `canceledAt`** (Convention #4): it deletes every other relation the ticket has. Clearing it restores the earlier status but not the links, and its reply still says Duplicate, so read the ticket again. The surviving ticket's relations do not list its duplicates.
8. **`blockedBy` keeps listing a blocker after it is finished.** Check the blocker's status before treating a ticket as blocked.
9. **Neither the `save_issue` reply nor `updatedAt` shows a relation change.** Confirm one with `get_issue({ id, fields: ["relations"] })`.

### Comments
10. **Threads are one level deep**: a reply to a reply is quietly attached to the thread's first comment.
11. **Deleting a comment also deletes its replies.**
12. **`list_comments` returns the newest first, whatever `orderBy` says.** Sort by `createdAt` to read a thread in order.

### Images and files
13. **`extract_images` reads only Linear-hosted images written as `![alt](url)`**, whatever its description says. To view a description's `<linear-image>` tags, rewrite each as `![alt](src)` first.
14. **An image from another website is dropped from a description without a word** (a comment keeps it). Upload it instead (see *Embed an image inline*).
15. **A `patch` can leave an expired image link in a description**: it saves that moment's signed link, and `get_issue` still returned it after it expired five minutes later. `extract_images` still fetched it; for any other download, take a fresh link from `get_attachment` or `list_comments`.
16. **`get_attachment` returns the file's content by default**, and only for a Linear upload: on a link it errors "Cannot fetch external URL". `format: "url"` returns the title and link instead, for either kind. `delete_attachment` works on either.
17. **`links` fills `subtitle` from the page's own description**, and adding a URL already attached does nothing, not even a new title. To rename a link, delete it with `delete_attachment` and add it again.

### Labels
18. **A label's group is in `parent`, as the group's name** (`"parent": "kickback"`). A label with no group has no `parent` key at all, so a `/` in a name proves nothing.
19. **`type/spike` is its own type, not a `chore`.** A spike succeeds when it produces an answer.
20. **A "Duplicate label name" error may not mean the write failed** *(not re-checked)*. Re-list with `list_issue_labels` before retrying.
21. **Reserved label names are blocked** *(not re-checked)*: `assignee`, `cycle`, `effort`, `estimate`, `hours`, `priority`, `project`, `state`, `status`, which would duplicate an issue's own fields.

### Statuses
22. **A status type in `state` picks one status of that type without a word.** `state: "started"` went to In Progress on a team whose In Review is `started` too. Pass a status's name or id.
23. **`get_issue_status` requires `id`, `name` and `team`, but looks up by `id` alone when it is given**, and a wrong `id` fails whatever the name. To look up by name, pass `id: ""`, or use `list_issue_statuses`.
24. **Where a ticket created without `state` lands depends on the team**: a projectless one may land in Triage where Triage is on, and where it is off, `state: "Triage"` fails. Always pass `state: "Backlog"` (see *Status lifecycle*).
25. **`canceledAt` keeps the first cancel** when a ticket is cancelled, reopened and cancelled again (`completedAt` and `startedAt` probably too). For when a ticket entered its current status, read the last entry of `stateHistory`.
26. **Project status names differ between workspaces; their `type` does not** (`planned`, `started`, `completed`, `canceled`, …). Filter on `type`.
27. **Linear may move a ticket by itself.** Each team's settings say whether a pull request opening, a review request or a merge moves a linked ticket, and the ticket's id in the branch name or the pull request's title links them (Linear's documentation). So after a merge, read the ticket's status, and if Linear has moved it further than the repo's `AGENTS.md` says, set it back. Seen 2026-11-26: Done two seconds after a merge, before anything was tested.

### The shape and size of replies
28. **`save_issue` returns the whole ticket, full description included, on every call**, so group edits into one call. On reads, `fields` trims a reply to what is named.
29. **`search_documentation` replies are huge**: one query returned 51 KB. Use it rarely, with a narrow query.
30. **For issues and projects, `id` is the readable identifier** (`CLO-123`, `P-CLO-12`) and `uuid` holds the UUID. Where a parameter asks for a UUID, pass `uuid`.
31. **Some list tools break the usual `{…, hasNextPage, cursor}` reply.** `list_issue_statuses` and `list_cycles` return a bare array; `list_milestones` and `list_templates` return their list with no paging.
32. **Names differ between input and output.** `estimate` goes in as a number and comes back as `{value, name}` (`{value: 3, name: "3 Points"}`). `milestone` goes in and `projectMilestone` comes out *(description)*.
33. **An unset field is either left out or `null`, depending on the field.** Left out: `assignee`/`assigneeId`, `project`/`projectId`, `parentId` and `estimate`. `null`: dates such as `dueDate` and `completedAt`, and any field named in `fields`.
34. **`save_milestone` returns a stripped object on create** (`{id, name, progress, sortOrder}`, without `targetDate` or `description` when unset) and the full one on update *(not re-checked)*.

## Pointers

- **Per-repo binding:** the repo's agent instructions name the team and issue prefix (`repo = team`, so this is fixed)
