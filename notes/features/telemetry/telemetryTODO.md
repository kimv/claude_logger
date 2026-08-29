---
type: index
description: Open work on measuring context and token usage — the OTEL spike, per-feature token tracking, and the file read log awaiting its first check.
feature: telemetry
status: active
---

# Telemetry TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[manual-test]`
`[automated-test]` or `[manual-and-automated-test]`. Detail lives in the linked
note. See [[TODO]] for vault-wide and cross-feature items.

## To test
Answers live in: [[Telemetry]] · [[A read is measured in its own table]] · [[Data types]] — the estimator the third item means is `vault_doctor/token_estimate.py`; there is no `token_usage.py`
- [ ] [automated-test] log everything to a different table -> link the sessionId and agentId to each row
- [ ] [automated-test] there's already a read tool hook -> this is what does the logging
- [ ] [automated-test] it extracts from the intercepted command the file it read -> uses vault_doctor/token_usage.py script to get an estimated usage and saves it to the db for both sonnet and opus
- [ ] [manual-test] the tail script for this should follow the same logic as logger/log_tail.py but do fancy formatter -> just print values separated by a " | " 
- [ ] [manual-test] the tail script takes an optional sessionId argument -> named, it shows only that session; omitted, it shows every session, with the session id as a column on every row either way
- [ ] [manual-test] the tail script can take an optional parameter --main-only which only shows what the main agent reads

## Features
Answers live in: [[Telemetry]] · [[Data types]]
- [ ] [feat] Spike: can I get context size when an agent's or a subagent's turn is finished and when they end?
- [ ] [feat] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [ ] [feat] try to keep the context under 120k -> nothing active to do for now on this except log things
