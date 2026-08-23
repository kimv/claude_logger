---
type: idea
kind: bug
feature: agent-ids
status: open
---

# Session id vs agent id

The two agent-identity bugs on [[TODO]]. Both root causes are understood and
both fixes are decided; neither is implemented yet.

## Main agent id was the session id

Gone from the code: the session id has a column of its own and the main thread
is recognised by its missing `agent_id`. Only the label is left —
[[Marking the main agent]].

## Subagents get no parent

Every subagent line logs `UNKNOWN_PARENT_AGENT_ID`. Cause and replacement:
[[Parent lineage without the sidecar]].

## Open question, answer before building the map

Where do the map's edges come from? A subagent spawned through the Agent tool
can be caught at `PreToolUse`, which fires in the parent and so carries the
parent's agent id. The subagents seen failing were not spawned that way — those
sessions contain no Agent tool call at all — so `PreToolUse` alone will not
cover them. Whether `SubagentStart` names a parent is unknown; its payload has
never been dumped. See [[Deferred v1 trigger points]].

Touches [[Hook]] (extraction) and [[Logger]] (formatting) — see
[[Agent ids logging]].
