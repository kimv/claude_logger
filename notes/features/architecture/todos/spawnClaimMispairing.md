---
type: todo
description: Why a SubagentStart claim in agent_spawns.py can take the wrong pending spawn — the oldest-first pairing that swaps two same-type children's model and name, and the read-then-append window where two children claim one spawn — with the measured window, and what PostToolUse heals and what it leaves wrong in the logs table.
feature: architecture
status: open
kind: bug
audience: claude
---

# A spawn claim can take the wrong spawn

`_claim_pending_spawn` in `logger/hook/agent_spawns.py` matches a starting child
to a pending spawn of its own agent type. Two separate defects make it take the
wrong one. [[parentLineage]] describes neither, and its sentence *a claim is
exact whenever the unclaimed spawns agree on the spawner* is true of the parent
only — the same record also carries the `tool_use_id` that [[agentIds]] reads
the child's model and name from, and those are not exact.

Both defects need two `Agent` calls of one agent type in a turn, which is the
case [[parentLineage]] built the claim for. A background spawn is answered by
its tool result before the child starts, so `lineage.knows(agent_id)` is already
true and neither fires.

## 1 — Oldest-first pairing swaps two children

`agent_spawns.py:118` takes `candidates[0]`, the oldest unclaimed spawn of the
type. Nothing makes `SubagentStart` arrive in the order the `Agent` calls were
made, so the second child can claim the first spawn and the first child the
second. Each then reads the other's model and name out of `fold_details`.

Reproduced with no concurrency at all: two spawns recorded as `opus`/`alpha`
then `haiku`/`beta`, their two children starting in the other order, gives the
`opus`/`alpha` child `model='haiku' name='beta'` and its sibling the reverse.

`guess` is `False` for both, because `agent_spawns.py:117` computes it from the
candidate **spawner** set alone and here the spawners agree. So the line gets no
`unconfirmed parent` subtitle, and the value it is wrong about is not the parent.

## 2 — Read then append lets two children claim one spawn

`agent_spawns.py:108` reads the whole lineage file and `:119` appends the edge.
Nothing between them is atomic, so two `SubagentStart` processes can both see
the same `unclaimed_spawns` list and both take `candidates[0]`.

The result is not a swap: both children get the **same** spawn's model and name,
and the other spawn is never claimed by anyone. `guess` is `False` again, for
the same reason as above.

Held at a barrier so the two overlap deliberately, 200 of 200 trials collided —
that rate is the barrier's, not a rate observed in the wild, and the review this
came from said it had reasoned the race rather than run it. What decides the
real rate is the window, measured from `read` being entered to the edge being on
disk:

| Spawn records in the session file | Median window |
| --- | --- |
| 2 | 56 µs |
| 20 | 102 µs |
| 100 | 284 µs |

It widens with the file because `read` re-parses every record each time. Two
hook processes are separate interpreters, so landing inside it is unlikely per
turn and gets likelier the longer a session runs.

## What heals, and what does not

`PostToolUse` corrects the **map**. A tool-result edge beats a claim in
`lineage_fold._fold` whatever the order, and `fold_details` then reads the model
and name off the right spawn. Verified for both defects: after both tool results
the children read `claude-opus-5`/`alpha` and `claude-haiku-4-5`/`beta`, with the
loser in `contradicted_agents`.

It does not correct the **rows already written**. `agent_origin.AgentOrigin.of`
calls `agent_ids.resolve_details` for every log row, so `model` and `agent_name`
are stored per row at write time. Every row a child writes between its own
`SubagentStart` and its parent's `PostToolUse` keeps the wrong model and name
for good, and says nothing about being unconfirmed.

## Fixing it

Not decided. Three directions, and the first two are independent of the third:

- **Widen `guess`** to `len(candidates) > 1` at `agent_spawns.py:117`. One word,
  and it makes both defects visible on the line. It stores the wrong model and
  name anyway, and it marks as unconfirmed a parent that [[parentLineage]]
  deliberately treats as exact.
- **Split the flag from the pairing.** The parent is exact when the spawners
  agree; the model and the name are not. Passing no `tool_use_id` to
  `record_edge` unless one candidate stands would make `fold_details` find no
  spawn rather than the wrong one, so the rows read `UNKNOWN_MODEL` and
  `UNKNOWN_AGENT_NAME` until the tool result lands — a gap instead of a lie, per
  [[unknownLogValues]].
- **Close the window** for defect 2. `lineage_store`'s design rules out a lock:
  its whole shape is one `os.write` under `O_APPEND`. So either an
  `fcntl.flock` held across read-and-append in the claim path alone, or
  claim-by-write — append the claim, re-read, and stand down when another
  agent's claim on the same `tool_use_id` sorts first.

Whichever lands, [[parentLineage]] needs the *exact* sentence amended to say
what the claim is exact **about**, and the scenarios go in
[[parentAgentIdCriteria]], which numbers to 16 today.
