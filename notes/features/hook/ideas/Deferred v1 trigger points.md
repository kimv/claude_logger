---
type: idea
kind: feature
feature: hook
status: open
---

# Deferred v1 trigger points

Marked "future version" in the v1 spec ([[Hooking into claude]]). Some have
since shipped.

## Trigger points
- subagent start — done, `SubagentStart` is registered and firing
- subagent work done — done, `SubagentStop` is registered and firing
- permission request — open; the event exists but its payload has never been
  seen here, so it stays defined and unregistered
- permission use, even when pre-approved — open

## Extra information
- current parent agent id -> maps to `parentAgentId`. Owned by [[Agent-ids]]
  now; the sidecar it currently reads is being dropped, see
  [[Parent lineage without the sidecar]].

## Open questions
- Does the `SubagentStart` payload name the spawning agent? Never dumped, and
  the answer decides how the replacement lineage map gets its edges — see
  [[Session id vs agent id]].
- Sub-subagents: the sidecar did carry `parentAgentId` at `spawnDepth` 2, so
  the depth itself was never the obstacle. Whatever replaces it has to reach
  the same depth.
