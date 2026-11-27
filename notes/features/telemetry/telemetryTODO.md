---
type: index
description: Open work on measuring context and token usage — the OTEL spike, per-feature token tracking, and the file read log, session panel and context column awaiting their first check.
feature: telemetry
status: active
---

# Telemetry TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[spike]` `[manual-test]`
`[automated-test]` or `[manual-and-automated-test]`. Detail lives in the linked
note. See [[TODO]] for vault-wide and cross-feature items.

## To test
Answers live in: [[cutAtTheCompaction]] · [[compactionCriteria]] · [[compactionsInOwnTable]]
- [ ] [manual-and-automated-test] show how many times a session has compacted — [[cutAtTheCompaction]]
- [ ] [manual-and-automated-test] webpage shows the context size before and after each compaction, e.g. `343k -> 35k` — [[cutAtTheCompaction]] 

## Features
Answers live in: [[telemetry]] · [[dataTypes]] · [[usageFromStatusLine]] · [[cutAtTheCompaction]]
- [ ] [feat] log what an mcp tool call costs the context — [[mcpContextCost]]
- [ ] [feat] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [ ] [feat] try to keep the context under 120k -> nothing active to do for now on this except log things
- [ ] [feat] show the project name above each session on the panel — [[projectAboveSession]]
- [ ] [feat] read the Fable week from Claude Code's cached `/usage` instead of asking the endpoint with the OAuth token — [[fableWeekFromCache]]
