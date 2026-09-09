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
Answers live in: [[telemetry]] · [[dearestAgentsWhenOverCap]]
- [ ] [manual-test] the panel draws only the five dearest agents of a session and counts the rest

## Features
Answers live in: [[telemetry]] · [[dataTypes]] · [[truncatedIdLinks]]
- [ ] [feat] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [ ] [feat] try to keep the context under 120k -> nothing active to do for now on this except log things
- [ ] [feat] show the project name above each session on the panel — [[projectAboveSession]]
- [ ] [feat] clicking an id on the panel opens a page of every file that agent read and what each one cost — restore [[truncatedIdLinks]] on v2, starting from the written `panel/page_test.py`
