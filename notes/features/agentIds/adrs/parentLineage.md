---
type: decision
description: How `parentAgentId` is resolved from a lineage map this project records itself, how a starting subagent claims the spawn that names its parent, and what that claim is and is not exact about.
feature: agentIds
status: active
---

# Parent lineage

`parentAgentId` comes from a lineage map this project records itself. No
Claude Code internal file is a dependency. The scenarios it has to satisfy are
[[parentAgentIdCriteria]].

## Determining the lineage

One append-only file per session, `logger/lineage/<session id>.jsonl`, written
by the hook from the three events that expose an edge:

| Event | What it gives |
| --- | --- |
| `PreToolUse` on `Agent` | fires inside the spawner, so its `agent_id` is the parent's: a pending spawn, recorded before the child exists |
| `SubagentStart` | the child claims a pending spawn of its own `agent_type` that no edge accounts for yet |
| `PostToolUse` on `Agent` | `tool_response.agentId` is the child's own id, so this edge needs no matching and overrides a claim |

Claiming happens before the line is written, which is what lets a
`Subagent Start` line name its parent. A claim is exact about the **parent**
whenever the unclaimed spawns agree on the spawner, which covers concurrent
spawns at one depth and at several. When they disagree, the line says
`+++ unconfirmed parent — ambiguous spawn claim +++` and the map is corrected
once the tool result lands.

It is never exact about **which** of those spawns the child came from, because
nothing orders `SubagentStart` by the calls that made it — and that is where the
model and the name are read from. So the claim takes the oldest candidate, to
keep the pool shrinking as children start, and records separately whether the
pairing was *forced*: one candidate standing, and no earlier claim of that type
having given up its own. An unforced pairing leaves the model and the name
unread, so the line carries `UNKNOWN_MODEL` and the agent's own type until the
tool result names the child — a gap rather than a sibling's values, per
[[unknownLogValues]]. The parent is unaffected, which is what the exactness rule
above is about.

An agent nothing saw spawn still reads `PARENT_CLAIM_NOT_FOUND`, never a guess,
so a gap stays distinguishable from a genuine root's `null`. See
[[unknownLogValues]] for the other two markers a parent can resolve to and
what each one means.

Storage is `logger/hook/lineage_store.py`, with `lineage_record.py` holding the
words a record is written in and `lineage_fold.py` deciding which of an agent's
records wins. Policy is `logger/hook/agent_ids.py` — see [[agentIds]].
