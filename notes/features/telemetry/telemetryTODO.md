---
type: index
description: Open work on measuring context and token usage — the OTEL spike, per-feature token tracking, logging the skills the SessionStart hook loads, and the file read log and session panel awaiting their first check.
feature: telemetry
status: active
---

# Telemetry TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[manual-test]`
`[automated-test]` or `[manual-and-automated-test]`. Detail lives in the linked
note. See [[TODO]] for vault-wide and cross-feature items.

## To test
Answers live in: [[Telemetry]] · [[A read is measured in its own table]] · [[Data types]] — the estimator the third item means is `vault_doctor/token_estimate.py`; there is no `token_usage.py`. The panel items are [[A panel owns its pane]] · [[Where an agent with no parent hangs]] · [[The panel counts the whole table every second]] · [[A truncated id links to the page that spells it out]]; the skills items are [[Two tables, folded in Python rather than joined in SQL]]
- [ ] [automated-test] log everything to a different table -> link the sessionId and agentId to each row
- [ ] [automated-test] there's already a read tool hook -> this is what does the logging
- [ ] [automated-test] it extracts from the intercepted command the file it read -> uses vault_doctor/token_usage.py script to get an estimated usage and saves it to the db for both sonnet and opus
- [ ] [manual-test] the tail script for this should follow the same logic as logger/log_tail.py but do fancy formatter -> just print values separated by a " | " 
- [ ] [manual-test] the tail script takes an optional sessionId argument -> named, it shows only that session; omitted, it shows every session, with the session id as a column on every row either way
- [ ] [manual-test] the tail script can take an optional parameter --main-only which only shows what the main agent reads
- [ ] [manual-test] every `file_reads` row carries the parent agent id, and `file_read_tail.py` still prints the same seven fields
- [ ] [manual-test] Log file reads -> separate table, linked to the agent id and now to its parent as well
- [ ] [manual-test] Ability to check logs by specific sessionId -> `session_panel.py` takes one as its required argument
- [ ] [manual-test] the panel draws the session as the root with the main agent's own reads, subagents under it, and their subagents under those
- [ ] [manual-test] each agent shows its file count and both token totals, with unmeasured reads marked `+` or `null` and never summed as zero
- [ ] [manual-test] the panel redraws in place as the database fills, and Ctrl+C restores the pane with the cursor visible
- [ ] [manual-test] a truncated id opens `session-<id>.html` in a browser at that agent's row -> Ctrl+click in Terminator
- [ ] [manual-test] piping the panel prints plain frames with no escape sequences and writes no page
- [ ] [manual-test] each agent's line names the skills it reached for, in yellow after its id, with a repeated skill named once
- [ ] [manual-test] an agent that triggered a skill and read nothing gets a line of its own, last among its siblings, with `null` for all three numbers
- [ ] [manual-test] a skill list too long for the pane is cut before the id is, and the id keeps its colour and its hyperlink
- [ ] [manual-test] the click-through page spells every skill name out in full, and its `whole session` row lists the distinct set

## Features
Answers live in: [[Telemetry]] · [[Data types]]
- [ ] [feat] Spike: can I get context size when an agent's or a subagent's turn is finished and when they end?
- [ ] [feat] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [ ] [feat] try to keep the context under 120k -> nothing active to do for now on this except log things
- [ ] [feat] log the skills the `SessionStart` hook loads, so the panel's skills column is what is in context rather than only what was reached for -> see [[Two tables, folded in Python rather than joined in SQL]] for why it was not done alongside the column, including what it would do to `session_lifecycle_test.py`
