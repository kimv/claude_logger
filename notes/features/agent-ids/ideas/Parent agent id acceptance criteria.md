---
type: idea
kind: bug
feature: agent-ids
status: open
audience: kim
---

# Parent agent id acceptance criteria

Scenarios the `parentAgentId` fix must satisfy. Awaiting Kim's review; on
approval these become the spec the implementation and its tests are written
against. Diagnosis: [[Session id vs agent id]]. Design:
[[Parent lineage without the sidecar]].

## Premises

These answer the open question [[Session id vs agent id]] holds — *where do the
map's edges come from* — from payloads dumped on 23 Aug 26 and from Claude
Code's own hook schemas. Every scenario below rests on them.

- **No hook payload names a parent.** `SubagentStart` carries only
  `session_id`, `transcript_path`, `cwd`, `prompt_id`, `agent_id`,
  `agent_type`. `SubagentStop` adds `agent_transcript_path`, `agent_type`,
  `stop_hook_active`, `last_assistant_message`. Neither has a parent field.
- **`PreToolUse` fires inside the spawning agent.** It carries `tool_name`,
  `tool_input`, `tool_use_id`, and the base `agent_id` — which is therefore the
  *spawner's* id, absent for the main thread. This is the only observable edge.
- **The spawning tool is `Agent`**, and `tool_input.subagent_type` may be
  omitted, in which case it is `general-purpose`.
- **Most subagent stops are unobservable.** 39 of the 48 `Subagent Work Done`
  lines in the 23 Aug log belong to agents that never fired `SubagentStart`,
  never appear in a transcript and never got a sidecar — Claude Code's own
  internal agents. No hook this project can register sees them spawn.

## Scenarios

### The main thread

**1 — The main thread has no parent**
Given a hook fires in the main thread, so the payload carries no `agent_id`
When the line is written
Then `parentAgentId` is absent and renders as the grey `null`.

### Subagents whose spawn was observed

**2 — The main thread spawned it**
Given the main thread called the `Agent` tool
And the subagent it spawned has started
When any line is written for that subagent
Then `parentAgentId` is the main agent's id, `---MAIN AGENT---` per
[[Marking the main agent]].

**3 — Another subagent spawned it**
Given subagent `A` called the `Agent` tool
When a line is written for subagent `B`, which started from that call
Then `parentAgentId` is `A`'s agent id, at any depth.

**4 — The start line already knows**
Given a subagent's spawn was observed
When `SubagentStart` fires for it
Then that line carries the resolved parent, not a marker.
*Today it cannot: the sidecar is written after the hook returns.*

**5 — The parent does not change mid-life**
Given a subagent logged a resolved parent at `SubagentStart`
When it later triggers a skill, and when `SubagentStop` fires
Then every one of those lines carries the same parent.

**6 — Several spawned in one turn**
Given the main thread called the `Agent` tool three times in one turn
When each of the three subagents logs
Then all three lines read `---MAIN AGENT---`, and no line borrows another
subagent's parent.

**7 — Concurrent spawns at different depths**
Given the main thread spawned `A` and `C`, and `A` spawned `B`, all in flight
together
When lines are written for all three
Then `B`'s parent is `A`, and `A`'s and `C`'s parent is `---MAIN AGENT---`.

### Subagents whose spawn was never observable

**8 — An agent nothing saw start**
Given `SubagentStop` arrives for an agent id no spawn record and no
`SubagentStart` ever named
When the line is written
Then `parentAgentId` is `UNKNOWN_PARENT_AGENT_ID` in red — never `null`, and
never a guessed parent.
*This is the honest outcome for the internal agents in the premises, not a
failure of the feature. A gap must stay distinguishable from a genuine root.*

### Robustness

**9 — The sidecar is gone**
Given Claude Code has written its sidecar beside a subagent transcript
When a parent is resolved
Then that file is never opened; the lineage map this project owns is the only
source.

**10 — Nothing may break a session**
Given the lineage map is missing, unreadable, corrupt, or half-written
When any hook runs
Then it logs `UNKNOWN_PARENT_AGENT_ID`, writes no traceback into the session,
and exits 0.

**11 — Concurrent hooks do not lose edges**
Given two hooks write to the lineage map at the same moment
When both have returned
Then both records are readable, with no interleaved or truncated line.

**12 — Sessions do not collide**
Given two Claude Code sessions run at once
When each resolves parents
Then neither reads the other's records, and a session's records do not
accumulate forever.

### The suite itself

**13 — A green suite must mean a resolved parent**
Given the test suite passes
Then at least one test asserted a real agent id as a parent, end to end from a
spawn to a later line.
*The old suite stayed green while the feature resolved nothing in practice —
see [[Parent lineage without the sidecar]].*

## Out of scope

Renaming the main thread's own `agent_id` from `main` to `---MAIN AGENT---` is
the other bug on [[TODO]]. It is named here only because scenarios 2, 6 and 7
have to spell out what a depth-1 parent reads as.
