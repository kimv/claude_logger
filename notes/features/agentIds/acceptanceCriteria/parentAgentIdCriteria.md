---
type: acceptance
description: The seventeen numbered given-when-then scenarios the `parentAgentId` fix had to satisfy, each naming the test that proves it. The worked example of the scenario format.
feature: agentIds
status: active
audience: kim
---

# Parent agent id acceptance criteria

The scenarios the `parentAgentId` fix had to satisfy, and does. Design:
[[parentLineage]].
One test per scenario in `logger/hook/agent_ids_test.py`,
`logger/hook/lineage_store_test.py` and `logger/hook/claude_hook_test.py`;
scenarios 1–4, 6, 7 and 14 also run against real sessions from
`logger/hook/live_lineage_check.py`.

Scenarios 3 and 5 name a `Test:` line; the rest do not yet. Those two are the
grandchild case, and `tests/subagent_lineage_test.py` covers them end to end —
see [[testing]] for why depth 2 is the level that proves anything. Every other
scenario is proven by the unit suites listed above, and
[[scenarioNamesTest]] resolves a `Test:` only against `tests/`, which
does not cover them. Each of those therefore reads as unproven and is suggested
work rather than an error.

## Premises

Where the map's edges come from. Verified against Claude Code `2.1.241`: the zod hook schemas in the
binary, and the `Agent` tool results in the session transcripts under
`~/.claude/projects/`.

- **No hook payload names a parent.** `SubagentStart` carries `session_id`,
  `transcript_path`, `cwd`, `prompt_id`, `agent_id`, `agent_type` and nothing
  else — read off the schema literal, not inferred from a dump.
  `SubagentStop` adds `agent_transcript_path`, `stop_hook_active`,
  `last_assistant_message`. Neither has a parent field.
- **Two events expose an edge, not one.**
  - `PreToolUse` fires inside the spawning agent and carries `tool_name`,
    `tool_input`, `tool_use_id` and the base `agent_id` — the *spawner's*,
    absent for the main thread. It arrives before the child exists.
  - `PostToolUse` carries all of that plus `tool_response`, whose `agentId` is
    the **child's** id. Present on all 14 `Agent` tool results in the
    transcripts, background and foreground alike. Late for a synchronous spawn,
    immediate for `run_in_background`.
- **The spawning tool is `Agent`**, and `tool_input.subagent_type` may be
  omitted, in which case it is `general-purpose`. `SubagentStart`'s `agent_type`
  uses the same spelling, so the two can be matched.
- **`prompt_id` cannot join them.** It is the top level user turn's id, the same
  value for the main thread and every descendant.
- **Most subagent stops are unobservable.** 44 of the 47 `Subagent Work Done`
  lines logged after both subagent hooks were registered on 23 Aug belong to
  agents that never fired `SubagentStart` and have no transcript — Claude Code's
  own internal agents. No hook this project can register sees them spawn.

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
[[markingMainAgent]].

**3 — Another subagent spawned it**
Given subagent `A` called the `Agent` tool
When a line is written for subagent `B`, which started from that call
Then `parentAgentId` is `A`'s agent id, at any depth.
Test: `G_a_subagent_spawned_another_W_a_line_is_written_T_the_parent_is_the_spawner`

**4 — The start line already knows**
Given a subagent's spawn was observed
When `SubagentStart` fires for it
Then that line carries the resolved parent, not a marker.

**5 — The parent does not change mid-life**
Given a subagent logged a resolved parent at `SubagentStart`
When it later triggers a skill, and when `SubagentStop` fires
Then every one of those lines carries the same parent.
Test: `G_a_subagent_spawned_another_W_a_line_is_written_T_the_parent_is_the_spawner`
*The e2e case covers the spawn and the stop; the skill in the middle is still
only unit-proven — see [[testingTODO]]'s open item on child agents and skills.*

**6 — Several spawned in one turn**
Given the main thread called the `Agent` tool three times in one turn
When each of the three subagents logs
Then all three lines read `---MAIN AGENT---`, and no line borrows another
subagent's parent, model or name.
*The parent is shared, so it is exact for all three. The model and the name are
per-spawn, and scenario 17 is what says what happens to them.*

**7 — Concurrent spawns at different depths**
Given the main thread spawned `A` and `C`, and `A` spawned `B`, all in flight
together
When lines are written for all three
Then `B`'s parent is `A`, and `A`'s and `C`'s parent is `---MAIN AGENT---`.

**14 — The claim was ambiguous**
Given two spawns are unclaimed at once and they name different spawners
When a subagent starts and can only be matched to one of them
Then it takes the older, its line says
`+++ unconfirmed parent — ambiguous spawn claim +++`, the map keeps
`guess: true`, and the `PostToolUse` tool result later corrects the map.
*A claim over spawns that agree on the spawner is exact about the parent and is not marked. What it is not exact about is scenario 17.*

**15 — The spawn ran in the background**
Given an `Agent` call made with `run_in_background`, whose tool result names the
child before the child starts
When `SubagentStart` fires for that child
Then the confirmed parent stands and the claim does not overwrite it.

**16 — The agent logs long after its spawn**
Given a subagent that has already stopped is resumed and logs again
When the line is written
Then the map still answers: reading it does not consume the edge, and a
session's records outlive the agent.

**17 — Two spawns of one type are in flight**
Given the main thread called the `Agent` tool twice for one agent type, naming
a different model and name on each call
When the two subagents start, in either order
Then each line reads `---MAIN AGENT---`, and neither borrows the other's model
or name: both read `UNKNOWN_MODEL` and their own agent type until the tool
results land, after which each reads what its own call asked for.
*A claim accounts for a spawn whether or not it can pair with it, so the pool
still shrinks and a later child of the type is not offered it again. What is
given up is only the attribution, and only until `PostToolUse` names the child.*

### Subagents whose spawn was never observable

**8 — An agent nothing saw start**
Given `SubagentStop` arrives for an agent id no spawn record and no
`SubagentStart` ever named
When the line is written
Then `parentAgentId` is `PARENT_CLAIM_NOT_FOUND` in red — never `null`, and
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
Then it logs `PARENT_CLAIM_NOT_FOUND`, writes no traceback into the session,
and exits 0.

**11 — Concurrent hooks do not lose edges**
Given two hooks write to the lineage map at the same moment
When both have returned
Then both records are readable, with no interleaved or truncated line.
*Each record is one `os.write` to a file opened `O_APPEND`, capped at 1024
bytes so it stays under `PIPE_BUF`. Optional fields are dropped to stay under
the cap; a record is never truncated.*

**12 — Sessions do not collide**
Given two Claude Code sessions run at once
When each resolves parents
Then neither reads the other's records, and a session's records do not
accumulate forever.
*One file per session, and every append unlinks lineage files last written more
than two days ago.*

### The suite itself

**13 — A green suite must mean a resolved parent**
Given the test suite passes
Then at least one test asserted a real agent id as a parent, end to end from a
spawn to a later line.
*A suite that asserts only the unknown markers passes while resolving no
parent at all, which is how this scenario came to be written down.*

## Out of scope

Renaming the main thread's own `agent_id` from `main` to `---MAIN AGENT---` was
the other bug on [[TODO]]. It is named here because scenarios 2, 6 and 7 have to
spell out what a depth-1 parent reads as, and it shipped alongside them.
