---
type: decision
feature: agent-ids
status: active
---

# Parent lineage without the sidecar

`parentAgentId` will come from a lineage map this project records itself. Claude
Code's internal files stop being a dependency.

## What the hook does today

`resolve_parent_agent_id` in `logger/hook/claude_hook.py` reads a sidecar Claude
Code writes beside each subagent transcript,
`<session dir>/subagents/agent-<agent id>.meta.json`. It carries `parentAgentId`
from `spawnDepth` 2 upwards and omits it at depth 1, where the main thread did
the spawning.

## Why it is being dropped

The sidecar exists only because a subagent got **its own transcript file**, and
some subagents never do. On 23 Aug 2026 two sessions each fired
`Subagent Work Done` carrying a real agent id while their transcripts hold no
Agent tool call and no `subagents/` directory was ever written. Every such line
resolves to `UNKNOWN_PARENT_AGENT_ID`. The layout is undocumented besides, so it
can move without warning.

The hook reads that absence as the SubagentStart write race it was designed
around, which makes a permanent gap look transient.

## Watch out when replacing it

The unit tests pass on the unknown-marker fallback, so the suite stayed green
while the feature resolved nothing in practice. Replacement tests have to assert
a real parent.

Which events can feed the map is still open — see [[Session id vs agent id]].
