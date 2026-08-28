---
type: index
status: active
---

# TODO

Titles only. An item scoped to one feature lives in that feature's own
`<feature>TODO.md` (e.g. [[hookTODO]]) — `vault.py todo` reads all of them
together. This file holds items that don't belong to a single feature. Every
item is tagged `[bug]`, `[feat]`, `[chore]`, `[manual-test]` or
`[automated-test]`.

## Bugs
- [ ] [bug] Skills are not logged if they are manually invoked by the user with the `/` command
- [ ] [bug] Skills invoked by the skill loader hook should be logged
- [ ] [bug] Bash(for f in "notes/Project overview.md" "notes/TODO.md" "notes/notes_management/Notes standards.md" "notes/notes_management/Vault guide.md"; do echo "########## $f"; cat "$f"; done)
Error: This session is isolated in the worktree /home/kim/dev/claude_harness/.claude/worktrees/notes-skills-audit, but this command is too complex to verify that it stays inside the worktree. Refusing to run it — a worktree-isolated session's git operations must target its own worktree. Split it into plain, separate commands and run them from /home/kim/dev/claude_harness/.claude/worktrees/notes-skills-audit.

## To test
- [ ] [chore] move all todos from this file to a new TODO.md file in their respective feature folder. make it a vault standard. leave the ones that don't belong in a general category in this file; inside the TODO.md file group the todo items if it makes sense; mark all todo items as [bug], [feat], or [chore], [manual-test], [automated-test]
- [ ] [automated-test] Log permission requests for agents -> whenever a permission is requested, a hook must be used for that; only write tests for main agent, add a todo in tests to test subagents;
- [ ] [manual-test] no more .gitkeep in empty folder + do not enforce the existence of empty folders
- [ ] [manual-test] instructions for claude: move done items from todo to "to test" and delete the note if it was a bug item after finishing working on the task
- [ ] [manual-test] Be more specific with unknown values in logs -> instead of UNKNOWN_PARENT_AGENT_ID use `The claim found no match`, `The claim was contradicted`, etc
- [ ] [manual-test] Update the adhd skill loader hook to be able to take an array of skills to load
- [ ] [manual-test] Stop loading notes and code files that aren't relevant — Reading rules in [[Notes standards]], "Read only what the task needs" in the notes skill, glosses on entry-note links
- [ ] [manual-test] Formatter: Indent child agents in logs; Indent grandchild agents twice

## Features
- [ ] [feat] Formatter: create note folder for formatter
- [ ] [feat] Spike: can I get context size when an agent's or a subagent's turn is finished and when they end?
- [ ] [feat] Log permission used (even if not requested, ex: when already approved)
- [ ] [feat] Log permission denied
- [ ] [feat] Log file reads -> separate table, link to agent id
- [ ] [feat] Ability to check logs by specific sessionId
- [ ] [feat] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [ ] [feat] try to keep the context under 120k -> nothing active to do for now on this except log things
- [ ] [feat] rename project to `claude_playground`
- [ ] [feat] add this repo to github

## Automatic cleanup
- [ ] [chore] Script to check for files that do not adhere to the vault's standards

## Cleanup
- [ ] [chore] formatter update: log timestamp before the title, one the same line; log agent ids on the next line like this: `id={currentAgentId} | session={sessionId} | parent={parentAgentId}`; the tag and the message go on a new line; the indents apply to all lines
- [ ] [chore] check comments don't duplicate notes
- [ ] [chore] check for stale notes

---
What this project is: [[Project overview]] · Conventions: [[Notes standards]] ·
Human map: [[Vault guide]]
