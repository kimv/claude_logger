---
type: decision
description: How `parentAgentId` is resolved from a lineage map this project records itself, instead of from Claude Code's internal files.
feature: agentIds
status: active
---

# Parent lineage 

`parentAgentId` comes from a lineage map this project records itself. Claude
Code's internal files are no longer a dependency. The scenarios it has to
satisfy are [[parentAgentIdCriteria]].

## Determining the lineage

One append-only file per session, `logger/lineage/<session id>.jsonl`, written
by the hook from the three events that expose an edge:

| Event | What it gives |
| --- | --- |
| `PreToolUse` on `Agent` | fires inside the spawner, so its `agent_id` is the parent's: a pending spawn, recorded before the child exists |
| `SubagentStart` | the child claims a pending spawn of its own `agent_type` that no edge accounts for yet |
| `PostToolUse` on `Agent` | `tool_response.agentId` is the child's own id, so this edge needs no matching and overrides a claim |

Claiming happens before the line is written, which is what lets a
`Subagent Start` line name its parent. A claim is exact whenever the unclaimed spawns agree on the spawner, which
covers concurrent spawns at one depth and at several. When they disagree, the
line says `+++ unconfirmed parent — ambiguous spawn claim +++` and the map is
corrected once the tool result lands.

An agent nothing saw spawn still reads `PARENT_CLAIM_NOT_FOUND`, never a guess,
so a gap stays distinguishable from a genuine root's `null`. See
[[unknownLogValues]] for the other two markers a parent can resolve to and
what each one means.

Storage is `logger/hook/lineage_store.py`, policy is
`logger/hook/agent_ids.py` — see [[agentIds]].