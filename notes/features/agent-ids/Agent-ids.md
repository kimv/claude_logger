---
type: feature
description: The three ids every log row carries — session id, agent id and parent agent id — where each comes from, and why the main thread is a special case. Both original bugs are fixed.
feature: agent-ids
status: active
---

# Agent ids

The three ids every log line carries — session, agent, parent agent. Split out
from [[Hook]] because the defect spanned extraction (hook) and formatting
(logger). Both bugs are fixed: the main thread is labelled, and a subagent names
the agent that spawned it at any depth.

## Decisions
- [[Marking the main agent]] — the main thread's label, `---MAIN AGENT---`, and
  why its absent `agent_id` is what identifies it.
- [[Parent lineage without the sidecar]] — the lineage map that replaced Claude
  Code's internal sidecar as the source of `parentAgentId`, and how a starting
  subagent claims its spawn.

## Notes
- [[Session id vs agent id]] — the two bugs, both closed
- [[Parent agent id acceptance criteria]] — given/when/then, and the payload
  evidence the design rests on. In `acceptance_criteria/` since
  [[Acceptance criteria get their own folder]]

## Code
- `logger/hook/agent_ids.py` — resolves the ids, decides what each event
  reveals about the lineage
- `logger/hook/lineage_store.py` — the append-only records behind it, one file
  per session
- `logger/hook/live_lineage_check.py` — drives real headless sessions and checks
  the parents they log; run by hand, it spends real tokens

## Related
- [[Deferred v1 trigger points]] (hook) — `parentAgentId` was deferred from v1;
  its `SubagentStart` question is now answered there.
- [[Agent ids logging]] (logger) — the log method's `agentId`/`parentAgentId`
  columns and their colours.
- [[Unknown log values]] — every reason `parentAgentId` resolves to one of its
  three unknown markers, and why a root's `null` is not one of them.

## Open work
See [[agentIdsTODO]].
