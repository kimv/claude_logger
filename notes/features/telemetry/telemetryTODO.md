---
type: index
description: Open work on measuring context and token usage — the OTEL spike, per-feature token tracking, and reading context size when a turn ends.
feature: telemetry
status: active
---

# Telemetry TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[manual-test]` or
`[automated-test]`. Detail lives in the linked note. See [[TODO]] for
vault-wide and cross-feature items.

## Features
Answers live in: [[Telemetry]] · [[Data types]]
- [ ] [feat] Spike: can I get context size when an agent's or a subagent's turn is finished and when they end?
- [ ] [feat] Implement OTEL telemetry-based context/token usage tracking, meant to track context on demand for a given session: enable CLAUDE_CODE_ENABLE_TELEMETRY with OTLP export (OTEL_LOGS_EXPORTER=otlp, OTEL_EXPORTER_OTLP_ENDPOINT), stand up a local OTLP collector, and aggregate claude_code.api_request events (input_tokens, output_tokens, cache_read_tokens) by session_id to get on-demand context usage per session
- [ ] [feat] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [ ] [feat] try to keep the context under 120k -> nothing active to do for now on this except log things
