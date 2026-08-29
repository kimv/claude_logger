---
type: index
description: Open work on measuring context and token usage — the OTEL spike, per-feature token tracking, and reading context size when a turn ends.
feature: telemetry
status: active
---

# Telemetry TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[manual-test]`
`[automated-test]` or `[manual-and-automated-test]`. Detail lives in the linked
note. See [[TODO]] for vault-wide and cross-feature items.

## Features
Answers live in: [[Telemetry]] · [[Data types]]
- [ ] [feat] Spike: can I get context size when an agent's or a subagent's turn is finished and when they end?
- [ ] [feat] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [ ] [feat] try to keep the context under 120k -> nothing active to do for now on this except log things

# File read logs
- [ ] [feat] log everything to a different table -> link the sessionId and agentId to each row
- [ ] [feat] there's already a read tool hook -> this is what does the logging
- [ ] [feat] it extracts from the intercepted command the file it read -> uses vault_doctor/token_usage.py script to get an estimated usage and saves it to the db for both sonnet and opus
- [ ] [feat] the tail script for this should follow the same logic as logger/log_tail.py but do fancy formatter -> just print values separated by a " | " 
- [ ] [feat] the tail script must take a sessionId argument and only display for that session
- [ ] [feat] the tail script can take an optional parameter --main-only which only shows what the main agent reads
