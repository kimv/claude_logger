---
type: feature
feature: agent-ids
status: active
---

# Agent ids

Agent-identity bugs: subagents don't get the correct `parentAgentId`, and the
main agent's id was the session id. Split out from [[Hook]] because the defect
spans extraction (hook) and formatting (logger). Diagnosed and decided, not yet
implemented — [[Session id vs agent id]] holds the bugs.

## Decisions
- [[Marking the main agent]] — the main thread's label, and how it is detected.
- [[Parent lineage without the sidecar]] — why Claude Code's internal sidecar
  is being dropped as the source of `parentAgentId`.

## Notes
- [[Session id vs agent id]] — the bugs
- [[Parent agent id acceptance criteria]] — given/when/then for the
  `parentAgentId` fix, awaiting review

## Related
- [[Deferred v1 trigger points]] (hook) — parentAgentId extraction was
  deferred from v1; carries the unanswered `SubagentStart` payload question.
- [[Agent ids logging]] (logger) — the log method's `agentId`/`parentAgentId`
  columns, already implemented and accepting the (currently wrong) value.

## Open work
- [[Session id vs agent id]]
- [[Parent agent id acceptance criteria]]

See [[TODO]] for everything currently open.
