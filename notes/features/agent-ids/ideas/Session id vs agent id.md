---
type: idea
description: The two agent-identity bugs, both fixed — the main agent id being the session id, and a subagent naming the wrong parent.
kind: bug
feature: agent-ids
status: done
---

# Session id vs agent id

The two agent-identity bugs on [[TODO]]. Both are fixed.

## Main agent id was the session id

The session id has a column of its own and the main thread is recognised by its
missing `agent_id`. It is labelled `---MAIN AGENT---` —
[[Marking the main agent]].

## Subagents get no parent

Every subagent line used to log `UNKNOWN_PARENT_AGENT_ID`. Cause and
replacement: [[Parent lineage without the sidecar]]. Only the agents Claude
Code spawns internally still read a marker instead of a real parent — now
`PARENT_CLAIM_NOT_FOUND`, which is the honest answer — nothing registerable
sees them start.

## The open question, answered

Where do the map's edges come from? From `PreToolUse` and `PostToolUse` on the
`Agent` tool, matched to `SubagentStart`, which names no parent of its own. The
evidence is in the premises of [[Parent agent id acceptance criteria]]; the
mechanism is in [[Parent lineage without the sidecar]].

Touches [[Hook]] (extraction) and [[Logger]] (formatting) — see
[[Agent ids logging]].
