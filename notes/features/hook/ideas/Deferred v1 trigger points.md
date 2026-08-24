---
type: idea
kind: feature
feature: hook
status: open
---

# Deferred v1 trigger points

Marked "future version" in the [[Hook]] v1 spec. Some have since shipped.

## Trigger points
- subagent start — done, `SubagentStart` is registered and firing
- subagent work done — done, `SubagentStop` is registered and firing
- subagent spawned — done, `PreToolUse` on the `Agent` tool, logged from inside
  the spawner
- permission request — open; the event exists but its payload has never been
  seen here, so it stays defined and unregistered
- permission use, even when pre-approved — open

`PostToolUse` on the `Agent` tool is registered too, but deliberately logs
nothing: it exists only to confirm a lineage edge.

## Extra information
- current parent agent id -> maps to `parentAgentId`. Done, and owned by
  [[Agent-ids]]; the sidecar it used to read is gone, see
  [[Parent lineage without the sidecar]].

## Open questions
- Does the `SubagentStart` payload name the spawning agent? Answered: no. Its
  schema is `agent_id` and `agent_type` only, read off the Claude Code binary
  rather than inferred from a dump — see [[Session id vs agent id]].
- Sub-subagents: reached. The lineage map resolves a parent at any depth, since
  a spawn is recorded from inside whichever agent makes the call.
