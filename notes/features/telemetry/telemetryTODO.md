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
Answers live in: [[telemetry]] · [[readInOwnTable]] · [[dataTypes]] — the estimator the third item means is `vault_doctor/token_estimate.py`; there is no `token_usage.py`. The panel items are [[panelOwnsPane]] · [[orphanAgentPlacement]] · [[panelCountsEverySecond]] · [[truncatedIdLinks]]; the skills items are [[foldInPython]]; the context item is [[contextMeasuredReadsEstimated]]
- [ ] [manual-and-automated-test] display context size in the session panel. explore ways to do that within the context of this project; make suggestions on implementations -> save to db or just get dynamically? 

## Features
Answers live in: [[telemetry]] · [[dataTypes]]
- [ ] [feat] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [ ] [feat] try to keep the context under 120k -> nothing active to do for now on this except log things
