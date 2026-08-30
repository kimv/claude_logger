---
type: index
description: Open work on the logger — skills not logged when invoked with a slash, permission logging, file-read logging, and splitting `logger.py`.
feature: logger
status: active
---

# Logger TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[spike]` `[manual-test]`
`[automated-test]` or `[manual-and-automated-test]`. Detail lives in the linked
note. See [[TODO]] for vault-wide and cross-feature items.

## Bugs
Answers live in: [[hook]] · [[skills]] · [[eventMessageContents]] · [[dataTypes]] · [[sessionPicksOwnSkill]] — none of it is in [[logger]]
- [ ] [bug] a lot of unmeasured reads reported when clicking on the id in the session panel logger
- [ ] [bug] name sometimes doesn't appear in session logger
	- [ ] [feat] If session has no name yet use the prompt that was given to it as a placeholder. Trim the tail
- [ ] [feat] refine the output when clicking session details -> prototype with me
- [ ] [spike] how does the initial context cache work when starting a session? am I being inefficient by loading skills via the hook instead of CLAUDE.md? Does adding stuff to CLAUDE.md automatically get added to the cache?
- [ ] [chore] rename vault to brain :)

## To test
Answers live in: [[unknownLogValues]] · [[dataTypes]] · [[eventMessageContents]] · [[agentIds]] · [[slashCommandIsSkill]] · [[telemetry]] · [[oneTreePerSession]] · [[loaderLogsSkill]] · [[costedByModelRan]] for the one token figure per line and where its model comes from · [[sessionAgentNameColumns]] · [[namesNotOnPayload]] · [[orphanAgentPlacement]] for the agent that has logged and read nothing · [[partialReadsNamedNotDeducted]] and [[truncatedIdLinks]] for the click-through page: what it lists per read, and why a partial read keeps the whole file's estimate
- [ ] [manual-test] every row carries a `session_name` and an `agent_name` beside the ids — check the id line still reads at a real terminal width, since the session name is cut to 20 characters and the pair separator is now a `/` three times over — [[sessionAgentNameColumns]]
- [ ] [manual-test] an interactive session shows its generated title in `session_name` a turn or two in, and `UNKNOWN_SESSION_NAME` before that — the e2e suite only ever sees the marker, because a headless run finishes first
- [ ] [manual-test] when clicking on session id it must show each file read, mention partial file reads, estimated token usage, current context and name

## Features
Answers live in: [[eventMessageContents]] · [[e2eBlindSpots]] for why a driven session never sees a permission prompt · [[dataTypes]] · [[logLevels]]
- [ ] [feat] Log permission used (even if not requested, ex: when already approved)
- [ ] [feat] Log permission denied

## Architecture refactor
- [ ] [feat] separation of concerns 
	- [ ] [feat] data classes + mappers
	- [ ] [feat] repositories
- [ ] [feat] no methods over 15 lines -> strong enforcement (9/10 strength)

# Session panel
- [ ] [feat] breakdown of which files were read by each agent?
- [ ] [feat] breakdown of stats
- [ ] [feat] max subagents displayed -> scale back to fit window better; subagents with biggest context are shown first; always show number of subagents, total file reads for subagents, and total token usage by subagents for each session
- [ ] [chore] merge back in the logger-session-panel branch from the worktree; check if there was a notes refactoring done and update the notes accordingly
- [ ] [feat] token cost breakdown per feature ->agentIds, architecture, guardrail, etc
- [ ] [feat] show agent effort
- [ ] [feat] token cost breakdown per note type -> todos, main note, 

# Cleanup
