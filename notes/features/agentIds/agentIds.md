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
- [[parentLineageNoSidecar]] — the lineage map that replaced Claude
  Code's internal sidecar as the source of `parentAgentId`, and how a starting
  subagent claims its spawn.

## Notes
- [[sessionIdVsAgentId]] — the two bugs, both closed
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
- [[deferredTriggerPoints]] (hook) — `parentAgentId` was deferred from v1;
  its `SubagentStart` question is now answered there.
- [[agentIdsLogging]] (logger) — the log method's `agentId`/`parentAgentId`
  columns and their colours.
- [[unknownLogValues]] — every reason `parentAgentId` resolves to one of its
  three unknown markers, and why a root's `null` is not one of them.

## Open work
See [[agentIdsTODO]].
