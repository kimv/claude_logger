---
type: feature
feature: agent-ids
status: active
---

# Agent ids

Agent-identity bugs: subagents don't get the correct `parentAgentId`, and the
main agent's id is actually the session id. Split out from [[Hook]] because
the defect spans extraction (hook) and formatting (logger). No fix yet — see
[[Session id vs agent id]] for the bug itself.

## Notes
- [[Session id vs agent id]] — the bug

## Related
- [[Deferred v1 trigger points]] (hook) — parentAgentId extraction was
  deferred from v1; also asks whether it can be obtained for sub-subagents.
- [[Agent ids logging]] (logger) — the log method's `agentId`/`parentAgentId`
  columns, already implemented and accepting the (currently wrong) value.

## Open work
- [[Session id vs agent id]]

See [[TODO]] for everything currently open.
