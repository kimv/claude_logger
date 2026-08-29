---
type: decision
description: How `parentAgentId` is resolved from a lineage map this project records itself, instead of from Claude Code's internal files.
feature: agent-ids
status: active
---

# Parent lineage without the sidecar

`parentAgentId` comes from a lineage map this project records itself. Claude
Code's internal files are no longer a dependency. Built; the scenarios it has to
satisfy are [[Parent agent id acceptance criteria]].

## Why the sidecar was dropped

The hook used to read `<session dir>/subagents/agent-<agent id>.meta.json`,
which Claude Code writes beside each subagent transcript. That file exists only
because a subagent got **its own transcript**, and most never do: on the 23 Aug
2026 log, 44 of the 47 `Subagent Work Done` events came from agents with no
transcript and no sidecar, so every one resolved to `UNKNOWN_PARENT_AGENT_ID`.
The layout is undocumented besides, and the hook read a permanent absence as the
`SubagentStart` write race it was designed around.

## What replaced it

One append-only file per session, `logger/lineage/<session id>.jsonl`, written
by the hook from the three events that expose an edge:

| Event | What it gives |
| --- | --- |
| `PreToolUse` on `Agent` | fires inside the spawner, so its `agent_id` is the parent's: a pending spawn, recorded before the child exists |
| `SubagentStart` | the child claims a pending spawn of its own `agent_type` that no edge accounts for yet |
| `PostToolUse` on `Agent` | `tool_response.agentId` is the child's own id, so this edge needs no matching and overrides a claim |

Claiming happens before the line is written, which is what lets a
`Subagent Start` line name its parent — the one thing the sidecar could never
do. A claim is exact whenever the unclaimed spawns agree on the spawner, which
covers concurrent spawns at one depth and at several. When they disagree, the
line says `+++ unconfirmed parent — ambiguous spawn claim +++` and the map is
corrected once the tool result lands.

An agent nothing saw spawn still reads `PARENT_CLAIM_NOT_FOUND`, never a guess,
so a gap stays distinguishable from a genuine root's `null`. See
[[Unknown log values]] for the other two markers a parent can resolve to and
what each one means.

Storage is `logger/hook/lineage_store.py`, policy is
`logger/hook/agent_ids.py` — see [[Agent-ids]].

## Watch out when replacing it

The sidecar tests passed on the unknown-marker fallback, so the suite stayed
green while the feature resolved nothing in practice. Any replacement has to
assert a real parent, end to end — scenario 13.
