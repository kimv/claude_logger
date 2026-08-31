---
type: todo
description: Why a SubagentStart claim in agent_spawns.py used to take the wrong pending spawn — the oldest-first pairing that swapped two same-type children's model and name, and the read-then-append window where two children claim one spawn — the measured window, and the `paired` flag that fixed both by separating what a claim accounts for from what it identifies.
feature: architecture
status: done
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

## What was done

The second direction, in the shape [[spawnClaimFixPlan]] settled on after the
suite showed the mechanism it recommended could not work as written. A claim
still binds the oldest candidate's `tool_use_id`, so the pool of unclaimed
spawns shrinks as children start; a new `paired` field on the edge record says
whether that spawn is also the one this child came from.

`paired` is False unless the pairing is **forced** — one candidate standing,
and no earlier claim of that type having given up its own pairing, which would
make this one a remainder rather than a match. `lineage_fold.fold_details`
declines to read the model and the name off an unpaired edge, so both read as
unobserved and the line carries `UNKNOWN_MODEL` and the agent's own type until
`PostToolUse` names the child. `fold_edges` ignores the field entirely, so the
parent is untouched — which is what [[parentLineage]] now says the claim is
exact about.

Both defects verified against the reproductions above: the two children that
swapped model and name now read neither, and the two that took one spawn read
neither. After the tool results, both read their own. `contradicted_agents`
still works on an unpaired claim, because the edge still names a spawn — the
one consequence the plan expected to have to accept did not arise.

Defect 2's window is untouched and still open, deliberately: with the pairing
given up whenever two candidates stand, a race has to be over exactly one
candidate to do harm. [[spawnClaimFixPlan]] holds the measurement and the case
for deferring it.

Written down in `logger/hook/lineage_record.py`, `lineage_store.py`,
`lineage_fold.py` and `agent_spawns.py`; scenario 17 of
[[parentAgentIdCriteria]] is the behaviour, and four tests in
`logger/hook/agent_ids_test.py` pin it.
