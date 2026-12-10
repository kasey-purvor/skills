---
name: hours-ticket
description: Work out Kasey's billable hours from his session messages and file a daily hours ticket. Use when he asks what hours are unfiled or asks for an hours ticket. Mostly used for freelance-profile work, but works in any profile.
---

# Hours ticket

## Count the time

1. Take the project's session files in the active profile: `~/.claude-<profile>/projects/<project folder>*/*.jsonl`. Top level only. Skip the `subagents` folders.
2. Keep only messages Kasey typed. Drop tool results, system and hook messages, messages from other sessions, slash commands, interrupts and compaction summaries.
3. Put them on one timeline. A gap of more than 30 minutes starts a new sitting.
4. A sitting lasts from its first message to its last. No padding.
5. A lone message counts as 30 minutes.
6. Add up per day (UK time). Round to the nearest 10 minutes.

## Report before filing

- Show each day: its sittings and the figure.
- Machine time (agents running unattended) is not billed.
- Kasey picks the figure. Never file without his word.

## The ticket

- One ticket per day worked, in that client's hours project.
- Copy the labels and section order of the last hours ticket there.
- Title: `YYYY-MM-DD — <project>: <what was done> (Nh)`
- Show what was done and the hours logged. A breakdown of hours by piece of work is fine, and so are the clock times of the sittings.
- No working. Nothing about how the hours were counted: no gap rule, no rounding, no raw totals. That stays in the conversation with Kasey. Older tickets showed it; do not copy that part.
- No AI attribution, and no mention of agents or sub-agents.
