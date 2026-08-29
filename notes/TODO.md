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
- [ ] [automated-test] Log permission requests for agents -> whenever a permission is requested, a hook must be used for that; only write tests for main agent, add a todo in tests to test subagents; -> move to loggerTODO.md
- [ ] [automated-test] Log permission requests for agents -> whenever a permission is requested, a hook must be used for that; only write tests for main agent, add a todo in tests to test subagents;
- [ ] [manual-test] no more .gitkeep in empty folder + do not enforce the existence of empty folders
- [ ] [manual-test] instructions for claude: move done items from todo to "to test" and delete the note if it was a bug item after finishing working on the task
- [ ] [manual-test] Be more specific with unknown values in logs -> instead of UNKNOWN_PARENT_AGENT_ID use `The claim found no match`, `The claim was contradicted`, etc -> move to loggerTODO.md
- [ ] [manual-test] Be more specific with unknown values in logs -> instead of UNKNOWN_PARENT_AGENT_ID use `The claim found no match`, `The claim was contradicted`, etc
- [ ] [manual-test] Update the adhd skill loader hook to be able to take an array of skills to load -> move to skillsTODO.md
- [ ] [manual-test] Update the adhd skill loader hook to be able to take an array of skills to load
- [ ] [manual-test] Stop loading notes and code files that aren't relevant — Reading rules in [[Notes standards]], "Read only what the task needs" in the notes skill, glosses on entry-note links

## Features
- [ ] [feat] Spike: can I get context size when an agent's or a subagent's turn is finished and when they end?
- [ ] [feat] Implement OTEL telemetry-based context/token usage tracking, meant to track context on demand for a given session: enable CLAUDE_CODE_ENABLE_TELEMETRY with OTLP export (OTEL_LOGS_EXPORTER=otlp, OTEL_EXPORTER_OTLP_ENDPOINT), stand up a local OTLP collector, and aggregate claude_code.api_request events (input_tokens, output_tokens, cache_read_tokens) by session_id to get on-demand context usage per session
- [ ] [feat] new feature: vaultDoctor -> scripts and docs to maintain vault standards. ex: check...
- [ ] [feat] spike: refactor the notes to have a more programmatic setup to reflect software architecture -> data types section with one source of truth, suggest todos when the code doesn't adhere to the standards, notes contain given-when-then UACs for both features and bugs(Claude expand here). Use sonnet subagents running on high effort to search online for top-rated repositories that do something similar. Have the subagents report back to you with a summary of their findings. Force the subagents to use /i-have-adhd. Then come up with a plan. The plan must be simple, no complicated findings, just 3-5 architectural decisions meant for a small to medium sized project.
- [ ] [feat] Log permission used (even if not requested, ex: when already approved) -> move to loggerTODO.md
- [ ] [feat] Log permission denied -> move to loggerTODO.md
- [ ] [feat] Log file reads -> separate table, link to agent id -> move to loggerTODO.md
- [ ] [feat] Ability to check logs by specific sessionId -> move to loggerTODO.md
- [ ] [feat] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [ ] [feat] try to keep the context under 120k -> nothing active to do for now on this except log things
- [ ] [feat] rename project to `claude_playground`
- [ ] [feat] add this repo to github

## Automatic cleanup
- [ ] [chore] Script to check for files that do not adhere to the vault's standards

## Cleanup
- [ ] [chore] check comments don't duplicate notes
- [ ] [chore] check for stale notes

---
What this project is: [[Project overview]] · Conventions: [[Notes standards]] ·
Human map: [[Vault guide]]
