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
Answers live in: [[cutAtTheCompaction]] · [[compactionCriteria]] · [[compactionsInOwnTable]] · [[fableWeekFromGetUsage]] · [[usageFromStatusLine]] · [[usageRowAfterReset]] · [[usageRowCriteria]] · [[searchPicksSession]] · [[sessionSearchCriteria]] · [[projectAboveSession]] · [[projectLineCriteria]] · [[namesNotOnPayload]] · [[contextClickOpensStats]] · [[contextStatsCriteria]]
- [ ] [manual-and-automated-test] show how many times a session has compacted — [[cutAtTheCompaction]]
- [ ] [manual-and-automated-test] webpage shows the context size before and after each compaction, e.g. `343k -> 35k` — [[cutAtTheCompaction]] 
- [ ] [manual-and-automated-test] fill the Fable week by asking a headless Claude Code for its `/usage` data, with no `/usage` run by anyone and no OAuth token read by the panel — [[fableWeekFromGetUsage]]
- [ ] [manual-and-automated-test] the Fable slot reads a stale figure after a manual reset, 30% where `/usage` says 58% — [[usageRowAfterReset]]
- [ ] [manual-and-automated-test] the week slot keeps its figure from before a manual reset, 55% where `/usage` says 38% — [[usageRowAfterReset]]
- [ ] [manual-and-automated-test] `claude-panel --search` lists the most recent sessions to pick one from, then draws that session alone with every subagent, not the five of [[dearestAgentsWhenOverCap]]
- [ ] [manual-and-automated-test] the `--search` list shows each session's current context, compactions and subagent count, in colour — [[searchPicksSession]]
- [ ] [manual-and-automated-test] a searched session taller than the pane scrolls with the arrow keys, PgUp, PgDn, Home, End and the wheel, every agent reachable and the footer kept at the foot — [[searchPicksSession]]
- [ ] [manual-and-automated-test] show the project name above each session on the panel — [[projectAboveSession]]
- [x] [manual-and-automated-test] show the worktree's name for a main session, and for each subagent that runs in one — [[projectAboveSession]]
- [ ] [manual-and-automated-test] draw the project and worktree name on the panel in a colour of its own, so it stands apart from the green session line under it — [[projectAboveSession]]
- [x] [manual-and-automated-test] label a subagent by its name, else its `Agent` call's `description`, else its agent type, cut at 30 characters — [[namesNotOnPayload]]
- [x] [manual-and-automated-test] raise the cap on the main thread's name from 20 to 30 characters, `NAME_LIMIT` in `panel/panel_format.py`
- [ ] [manual-and-automated-test] show how many times each subagent has compacted on its own line, and only the main thread's on the session line — [[cutAtTheCompaction]]
- [ ] [manual-and-automated-test] click a session's `ctx` to swap the pane for its subagents counted by model and effort, each group's contexts drawn as a box plot with its min, q1, median, q3 and max beside it, and click `← back to the panel` to return — [[contextClickOpensStats]]
- [ ] [manual-and-automated-test] [quick-win] print a stats group of one subagent's context once, under `med`, instead of five times — [[contextClickOpensStats]]
- [ ] [manual-and-automated-test] [quick-win] label the stats header's scale at its midpoint too, e.g. `0 … 126.6k … 253.2k` — [[contextClickOpensStats]]
- [ ] [manual-and-automated-test] end a stats row with how many of its subagents compacted, since a compacted subagent's context understates how full it ran — [[contextClickOpensStats]]
- [ ] [manual-and-automated-test] show each stats group's share of the session's read cost — [[contextClickOpensStats]]
- [ ] [manual-and-automated-test] mark where 200k and 1M tokens fall on the stats bar with a grey tick, labelled in the header, since no subagent's context window is recorded — [[contextClickOpensStats]]
- [ ] [manual-and-automated-test] click a group's row in the stats view to list its subagents, largest context first, each id a link to its page — [[contextClickOpensStats]]

## Features
Answers live in: [[telemetry]] · [[dataTypes]] · [[usageFromStatusLine]] · [[cutAtTheCompaction]] · [[namesNotOnPayload]] · [[contextClickOpensStats]]
- [ ] [feat] log what an mcp tool call costs the context — [[mcpContextCost]]
- [ ] [feat] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [ ] [feat] try to keep the context under 120k -> nothing active to do for now on this except log things
