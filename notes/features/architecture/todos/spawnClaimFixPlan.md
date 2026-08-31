---
type: todo
description: Which of the three fixes for the spawn claim to take, measured against 97 real lineage files — why binding no tool_use_id while two candidates stand is the one to land, why widening guess is rejected, and why the fcntl lock can wait.
feature: architecture
status: open
kind: bug
audience: kim
---

# Fixing the spawn claim

The defects are [[spawnClaimMispairing]], which left the fix undecided between
three directions. This is the recommendation and what it rests on. The decision
is yours; the measurements are not.

## What the real files say

97 lineage files under `logger/lineage/`, holding 41 spawn records and 33
claims across 13 sessions that spawned anything.

| Measured | Result |
| --- | --- |
| Most same-type spawns unaccounted for at once | **1**, at every one of the 41 spawns |
| Claims written after that agent's own tool result | **10 of 33** |
| Claims a tool result later contradicted | **0** |

The first number is the precondition both defects need, and it has never been
met: every `Agent` call in this corpus was answered before the next one was
recorded, so no claim has ever had two candidates to choose between.

The second is the read-then-append window of defect 2, crossed in production
30% of the time. A claim can only be written after that agent's tool result if
the read at `agent_spawns.py:108` preceded an append that its own append at
`:119` followed. The crossings are harmless here for the same reason the first
number is 1 — the record that landed in the window was for the same spawn.

So both defects are latent rather than live: the window is wide open and gets
crossed routinely, and what is missing is the second concurrent spawn. The
first turn that makes two `Agent` calls of one type supplies it.

## The recommendation

**Take direction 2 — bind no `tool_use_id` unless one candidate stands — and
defer the rest.** Run against `lineage_fold` as it stands:

| Records | `model` / `name` the child reads |
| --- | --- |
| Today, two children starting in the other order | `haiku`/`beta` and `opus`/`alpha` — swapped |
| Today, both reading before either appends | `opus`/`alpha` for both |
| Direction 2, two candidates standing | `None` and `None` |
| Direction 2, after both tool results | `claude-opus-5`/`alpha` and `claude-haiku-4-5`/`beta` |

`fold_details` reads the model and the name off `spawn_of.get(edge.tool_use_id)`,
so an edge binding nothing finds no spawn rather than the wrong one, and the row
reads `UNKNOWN_MODEL` and the agent's type until the tool result lands — a gap
instead of a lie, per [[unknownLogValues]]. The parent is unaffected: it comes
from `oldest.spawner`, and the whole point of [[parentLineage]]'s exactness rule
is that the candidates agree on it.

It also fixes a case neither defect names. A spawn whose agent died before
starting stays unclaimed for the rest of the session, and today the next child
of that type binds it and takes its model and name. Two candidates standing
means it now binds neither.

Three consequences to accept:

1. A claim with no `tool_use_id` can never be contradicted —
   `contradicted_agents` keys on the spawn — so that child reads
   `PARENT_CLAIM_NOT_FOUND` rather than `PARENT_CLAIM_CONTRADICTED` in the one
   case where no tool result ever arrives.
2. `unclaimed_spawns` no longer shrinks as those children start, so every
   sibling in the same turn also binds nothing. That is consistent rather than
   accidental: none of them can be paired.
3. Scenario 6 of [[parentAgentIdCriteria]] says *no line borrows another
   subagent's parent*, which stayed true throughout. It is the model and the
   name that were borrowed, and the scenario has to say so.

## Why not the other two

**Widening `guess` to `len(candidates) > 1`** marks the parent unconfirmed when
the parent is exact. It puts a subtitle on the one field that was right and
leaves the two that were wrong unmarked, and it contradicts [[parentLineage]]
head on. Reject it.

**Closing the window with `fcntl.flock`** is the right shape for defect 2 and
costs more than it currently buys. With direction 2 in, two children racing over
two candidates both bind nothing, so the harmful outcome needs a race over
exactly one candidate — the second spawn's `PreToolUse` still not on disk when
its child starts. Worth doing when the in-flight number stops being 1; not
before. A lock in the claim path alone does not stop a spawn or a tool result
appending mid-window, so scope it deliberately rather than by reflex.

## What lands with the change

- `agent_spawns.py:117-127` — the two lines, and a docstring saying what the
  claim is exact **about**.
- [[parentLineage]] — the sentence *a claim is exact whenever the unclaimed
  spawns agree on the spawner* names the parent only. Amend it to say the model
  and the name are not exact, and what they read instead.
- [[parentAgentIdCriteria]] — scenario 6 gains the model and the name, and a
  new scenario covers two same-type spawns in flight. It numbers to 16 today.
- [[spawnClaimMispairing]] — deleted with the bug, per the writing rules in
  [[notesStandards]].
- `logger/hook/agent_ids_test.py:409` already builds two candidates agreeing on
  the spawner and asserts only that the claim is not a guess. It needs the model
  and the name asserted beside that flag, which is the assertion whose absence
  let both defects through the suite.
