---
type: index
status: active
---

# TODO

Titles only. Each item links to the feature it belongs to — open that feature's
note to find the detail.

## Bugs
- [ ] Skills are not logged if they are manually invoked by the user with the `/` command
- [ ] Skills invoked by the skill loader hook should be logged
- [ ] Logger hooks fail when `CLAUDE_PROJECT_DIR` is not the repo root — [[Hook]] -this might be fixed?
- [ ] Bash(for f in "notes/Project overview.md" "notes/TODO.md" "notes/notes_management/Notes standards.md" "notes/notes_management/Vault guide.md"; do echo "########## $f"; cat "$f"; done)
Error: This session is isolated in the worktree /home/kim/dev/claude_harness/.claude/worktrees/notes-skills-audit, but this command is too complex to verify that it stays inside the worktree. Refusing to run it — a worktree-isolated session's git operations must target its own worktree. Split it into plain, separate commands and run them from /home/kim/dev/claude_harness/.claude/worktrees/notes-skills-audit.
- [ ] Double check: main session ending logs as "Subagent work done"
- [ ] Guardrail blames Claude for Kim's own edits: the snapshot is written once per session, so anything Kim removes or rewords after it (a `/clear` does not refresh it) reads as a removal at the next Stop — [[Guardrail]]
- [ ] Guardrail blocks the one note deletion the notes skill asks for: finishing a Bugs item should let Claude delete that bug's note, but the hook sees any missing note path as a violation — [[Guardrail]]

## To test
- [ ] Log permission requests for agents -> whenever a permission is requested, a hook must be used for that; only write tests for main agent, add a todo in tests to test subagents;
- [ ] no more .gitkeep in empty folder + do not enforce the existence of empty folders
- [ ] instructions for claude: move done items from todo to "to test" and delete the note if it was a bug item after finishing working on the task
- [ ] Be more specific with unknown values in logs -> instead of UNKNOWN_PARENT_AGENT_ID use `The claim found no match`, `The claim was contradicted`, etc
- [ ] Update the adhd skill loader hook to be able to take an array of skills to load
- [ ] ADHD skill should load on every session start — [[Skills]]
- [ ] Stop loading notes and code files that aren't relevant — Reading rules in [[Notes standards]], "Read only what the task needs" in the notes skill, glosses on entry-note links
- [ ] `live_lineage_check.py` still reports the right parents now that it reads rows instead of parsing lines — [[Agent-ids]]
- [ ] Check the notes and determine if anything should be moved to skills instead or whether a skill should reference any notes directly
- [ ] Check for inconsistencies or conflicting instructions within the notes, skills and between them
- [ ] Tests should be more E2E -> manually run a claude command on sonnet/low -> do an action -> assert item was added to db
- [ ] Formatter: Indent child agents in logs; Indent grandchild agents twice

## Features
- [ ] Formatter: create note page
- [ ] Log permission used (even if not requested, ex: when already approved)
- [ ] Log file reads -> separate table, link to agent id
- [ ] Ability to check logs by specific sessionId
- [ ] Deferred v1 trigger points — [[Hook]]
- [ ] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [ ] try to keep the context under 120k -> nothing active to do for now on this except log things 
- [ ] rename project to `claude_playground`
- [ ] add to github

## Automatic cleanup
- [ ] Script to check for files that do not adhere to the vault's standards
- [ ] add a "date added" field in the TODO list for each item; it should only contain the day. if you find an item that doesn't have the day then look at the commit history and add it yourself

## Cleanup
- [ ] move all todos from this file to a new file in their respective feature folder. make it a vault standard. leave the ones that don't belong in a general category in this file
- [ ] formatter update: log timestamp before the title, one the same line; log agent ids on the next line like this: `id={currentAgentId} | session={sessionId} | parent={parentAgentId}`; the tag and the message go on a new line; the indents apply to all lines
- [ ] check comments don't duplicate notes 
- [ ] Split up the hook script — [[Hook]]
- [ ] Move hook config into settings.json — [[Hook]]
- [ ] Split up the logger — [[Logger]]
- [ ] Collapse tests into patterns — [[Logger]]

---
What this project is: [[Project overview]] · Conventions: [[Notes standards]] ·
Human map: [[Vault guide]]
