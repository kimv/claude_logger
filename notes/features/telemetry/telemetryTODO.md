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

## Features
Answers live in: [[Telemetry]] · [[Data types]]
- [ ] [feat] display context size in the session panel. explore ways to do that within the context of this project; make suggestions on implementations -> save to db or just get dynamically? 
- [ ] [feat] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [ ] [feat] try to keep the context under 120k -> nothing active to do for now on this except log things
