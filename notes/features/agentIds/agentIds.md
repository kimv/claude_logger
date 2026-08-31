---
type: feature
description: The three ids every log row carries — session id, agent id and parent agent id — where each comes from, and why the main thread is a special case. Both original bugs are fixed.
feature: agentIds
status: active
---

# Agent ids

The three ids every log line carries — session, agent, parent agent. Split out
from [[hook]] because the defect spanned extraction (hook) and formatting
(logger). Both bugs are fixed: the main thread is labelled, and a subagent names
the agent that spawned it at any depth.

## Decisions
- [[markingMainAgent]] — the main thread's label, `---MAIN AGENT---`, and
  why its absent `agent_id` is what identifies it.
- [[parentLineage]] — the lineage map this project records as the source of
  `parentAgentId`, and how a starting subagent claims its spawn.
- [[nullParentReadsAsUnplaced]] — what a NULL parent means on a row that is
  not the main thread's, and why the log and the panel had been drawing such a
  row two different ways.

## Notes
- [[parentAgentIdCriteria]] — given/when/then, and the payload
  evidence the design rests on. In `acceptanceCriteria/` since
  [[acceptanceCriteriaFolder]]

## Code
- `logger/hook/agent_ids.py` — resolves the ids, decides what each event
  reveals about the lineage
- `logger/hook/lineage_store.py` — the append-only records behind it, one file
  per session
- `logger/hook/live_lineage_check.py` — drives real headless sessions and checks
  the parents they log; run by hand, it spends real tokens

## Related
- [[agentIdsLogging]] (logger) — the log method's `agentId`/`parentAgentId`
  columns and their colours.
- [[unknownLogValues]] — every reason `parentAgentId` resolves to one of its
  three unknown markers, and why a root's `null` is not one of them.
- [[spawnClaimMispairing]] (architecture) — open bug; a `SubagentStart`
  claim can take the wrong pending spawn, so two same-type children log
  each other's model and name with no unconfirmed marker.

## Open work
See [[agentIdsTODO]].
