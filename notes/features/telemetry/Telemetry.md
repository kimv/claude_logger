---
type: feature
description: How much context and how many tokens a session actually costs. Nothing is built yet — the feature exists because four TODO items were asking the same question from different angles.
feature: telemetry
status: open
---

# Telemetry

How much context and how many tokens a session actually costs. Nothing is built
yet — this feature exists because four items in [[TODO]] were all asking the
same question from different angles, and none of them belonged to [[Logger]],
which records *what happened* rather than *what it cost*.

The shape being considered:

- **On demand, per session.** The question is "how much context is this session
  using right now", not "how much did the project burn this month".
- **OTEL as the source.** Claude Code emits `claude_code.api_request` events
  with `input_tokens`, `output_tokens` and `cache_read_tokens` when
  `CLAUDE_CODE_ENABLE_TELEMETRY` is set; aggregating those by `session_id` is
  the cheapest route to a real number.
- **A budget, not a limit.** Keeping a session under ~120k is a habit to
  measure, not something to enforce in code.

Where this touches other features: [[Hook]] owns the trigger points a
turn-boundary measurement would need, and [[Logger]] owns the table any figure
would eventually be written to.

## Open work
See [[telemetryTODO]].
