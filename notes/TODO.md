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
- [ ] Guardrail blames Claude for Kim's own edits: the snapshot is written once per session, so anything Kim removes or rewords after it (a `/clear` does not refresh it) reads as a removal at the next Stop — [[Guardrail]]

# To test
- [ ] Test if main agent work done gets logged
- [ ] Check for inconsistencies or conflicting instructions within the notes, skills and between them
- [ ] ADHD skill should load on every session start — [[Skills]]
- [ ] Stop loading notes and code files that aren't relevant — Reading rules in [[Notes standards]], "Read only what the task needs" in the notes skill, glosses on entry-note links
- [ ] Subagents don't have the correct parentAgentId field set — resolved from a lineage map this project records, [[Parent lineage without the sidecar]]
- [ ] Subagent Spawned log event event must contain model and effort of the newly created agent
- [ ] Subagent Start log event must contain model and effort
- [ ] A live session's hooks write rows to `logger/logs_output/app.db`, and `log_tail.py` prints them within a second, coloured — [[A table rather than a log file]]
- [ ] `live_lineage_check.py` still reports the right parents now that it reads rows instead of parsing lines — [[Agent-ids]]
- [ ] A real session ending writes one `Session End` row, black banner, for every reason Claude Code can end on — [[Hook]]
- [ ] Check SessionEnd hook works
- [ ] The live `app.db` gains the model and effort columns on the next write without losing a row — [[Model and effort as columns]]
- [ ] All three column markers print red in a live tail, and `effort=none` does not — [[Unknown log values]]

## Features
- [x] Check if they're already documented first -> Document all possible reasons for UNKNOWN_PARENT_AGENT_ID, UNKNOWN_MODEL, and UNKNOWN_EFFORT; make a note to document all future reasons for unknown values; 
- [x] all unknown values must be logged with red: UNKNOWN_PARENT_AGENT_ID, UNKNOWN_MODEL, and UNKNOWN_EFFORT and any future logs as well
- [x] Register the `SessionEnd` hook — nothing logs a session ending today, title should be black — [[Hook]]
- [x] Log the model and effort as a separate field for all logs -> new fields in the db table: model, effort; 
- [ ] Tests should be more E2E -> manually run a claude command on sonnet/low -> do an action -> assert item was added to db
- [ ] Ability to check logs by specific sessionId
- [ ] Can I log when an agent finished a turn? 
- [ ] Make the Skill invocation log title yellow
- [ ] Make it clear that SubagentSpawned is coming from the parent -> rename it to make it clear?
- [ ] Create a skill to work on worktrees, new branch, and checking if there were updates made to the parent branch before merging the work back in; if there were updates, address the conflicts, which can be git conflicts, contextual conflicts within the notes or skills, or implementation conflicts; mention that the user might have uncommited changes that they made themselves
- [ ] Deferred v1 trigger points — [[Hook]]
- [ ] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [ ] try to keep the context under 120k -> nothing active to do for now on this except log things 
- [ ] rename project to `claude_playground`
- [ ] add to github

## Automatic cleanup
- [ ] enforce few items in todo; periodically check for stale items to keep the list moving and up to date - is this a regular_cleanup.py script?
- [ ] Script to check for files that do not adhere to the vault's standards
- [ ] instructions for claude: move done items from todo to "to test" and delete the note if it was a bug item after finishing working on the task
- [ ] add a "date added" field in the TODO list for each item; it should only contain the day. if you find an item that doesn't have the day then look at the commit history and add it yourself

## Cleanup
- [ ] Check the notes and determine if anything should be moved to skills instead or whether a skill should reference any notes directly
- [ ] Split up the hook script — [[Hook]]
- [ ] Move hook config into settings.json — [[Hook]]
- [ ] Split up the logger — [[Logger]]
- [ ] Collapse tests into patterns — [[Logger]]

---
What this project is: [[Project overview]] · Conventions: [[Notes standards]] ·
Human map: [[Vault guide]]
