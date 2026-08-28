---
type: index
status: active
---

# TODO

Titles only. Each item links to the feature it belongs to — open that feature's
note to find the detail.

## Bugs
- [ ] Logger hooks fail when `CLAUDE_PROJECT_DIR` is not the repo root — [[Hook]]
- [ ] Double check: main session ending logs as "Subagent work done"
- [ ] Why is "subagent work done" being logged 3 times?
- [x] Do not remove items from the todo list -> that is a user's job. It's already mentioned but it didn't work. Also, don't delete the note file.

# To test
- [ ] Test if main agent work done gets logged
- [ ] ADHD skill should load on every session start — [[Skills]]
- [ ] Stop loading notes and code files that aren't relevant — Reading rules in [[Notes standards]], "Read only what the task needs" in the notes skill, glosses on entry-note links
- [ ] Subagents don't have the correct parentAgentId field set — resolved from a lineage map this project records, [[Parent lineage without the sidecar]]
- [ ] Subagent Spawned log event event must contain model and effort of the newly created agent
- [ ] Subagent Start log event must contain model and effort
- [ ] A live session's hooks write rows to `logger/logs_output/app.db`, and `log_tail.py` prints them within a second, coloured — [[A table rather than a log file]]
- [ ] `live_lineage_check.py` still reports the right parents now that it reads rows instead of parsing lines — [[Agent-ids]]
- [x] SessionStart title should be green; SubagentStart title should be a darker green; SubagentWorkDone should be grey 
- [x] Guardrail blocks a stop after a TODO item is removed or a note is deleted, and lets a tick-off or a move through — [[Guardrail]]
- [x] The guardrail against todo items being removed by claude should not live in vault.py -> it should be a Start+End hook enforcing it by comparing file states; The guardrail's behaviour must change so that Claude is allowed to check items, move them to the test section or add items. It must never remove them. — [[Guardrail]]

## Features
- [ ] Document all possible reasons for UNKNOWN_PARENT_AGENT_ID, UNKNOWN_MODEL, and UNKNOWN_EFFORT; make a note to document all future reasons for unknown values; Check if it's already documented first
- [ ] all unknown values must be logged with red: UNKNOWN_PARENT_AGENT_ID, UNKNOWN_MODEL, and UNKNOWN_EFFORT and any future logs as well
- [ ] Register the `SessionEnd` hook — nothing logs a session ending today, title should be black — [[Hook]]
- [ ] Can I log when an agent finished a turn?
- [ ] Make the Skill invocation log title yellow
- [ ] Deferred v1 trigger points — [[Hook]]
- [ ] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [x] Save to sql db table instead of file. Create a script that checks for a new row every second and prints the new row to the terminal.  Each field (title, agentId, parentAgentId, timestamp, etc) would be stored as a field in a table and the current formatting would be stripped. The polling script should poll every second to see if there's a new log. The output of the script must have the same formatting as the current output
- [ ] try to keep the context under 120k -> nothing active to do for now on this except log things 
- [ ] rename project to `claude_playground`
- [ ] add to github

## Automatic cleanup
- [ ] enforce few items in todo; periodically check for stale items to keep the list moving and up to date - is this a `cleanup` skill?
- [ ] Script to check for files that do not adhere to the vault's standards
- [ ] remove done items from todo and delete the note if it was a bug item
- [ ] add a "date added" field in the TODO list for each item; it should only contain the day. if you find an item that doesn't have the day then look at the commit history and add it yourself

## Cleanup
- [ ] Split up the hook script — [[Hook]]
- [ ] Move hook config into settings.json — [[Hook]]
- [ ] Split up the logger — [[Logger]]
- [ ] Collapse tests into patterns — [[Logger]]

---
What this project is: [[Project overview]] · Conventions: [[Notes standards]] ·
Human map: [[Vault guide]]
