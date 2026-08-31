---
type: todo
description: Which of the three fixes for the spawn claim was taken, measured against 97 real lineage files — why the recommended mechanism of binding no tool_use_id corrupts the parent it was meant to protect, what replaced it, why widening guess is rejected, and why the fcntl lock can wait.
feature: architecture
status: done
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

## What the suite said about the mechanism

Direction 2's **goal** is right and shipped. The **mechanism** recommended
above — pass no `tool_use_id` — does not work, and two existing tests said so
the first time it ran.

A bound `tool_use_id` does two jobs, and unbinding it gives up both. Besides
identifying which spawn started the child, it is what `claimed_tool_use_ids`
counts, so binding nothing means the pool of unclaimed spawns never shrinks.
Consequence 2 above saw half of this and called it consistent; what it missed is
that the pool does not shrink *afterwards* either. Those spawns stay candidates
for the rest of the session, so the next child of that type — including one at
another depth, whose own spawn is unambiguous — sees several candidates,
becomes a `guess`, and takes the oldest one's spawner. That is scenario 7 of
[[parentAgentIdCriteria]], and it fails: `B`'s parent reads `---MAIN AGENT---`
where it should read `A`. Direction 2 as written corrupts the parent, which is
the one field it was chosen to leave exact.

The two jobs had to be separated instead. The claim keeps binding the oldest
candidate, and a new `paired` field on the edge record says whether that spawn
is the one this child came from. `fold_details` reads the model and the name
only off a paired edge; `fold_edges` and `claimed_tool_use_ids` ignore the field
and behave exactly as before.

One further correction the suite forced: a sole candidate is not proof of a
match. When an earlier claim of the same type gave up its pairing, what it left
behind is a remainder, and the next child was pairing with it confidently — the
same swap, displaced by one child. So pairing requires the candidate to be sole
**and** no standing claim of that type to be unpaired. It is read off the folded
edges, so a claim a tool result has already replaced stops holding its type
suspect, which makes the restriction expire within the turn.

Consequence 1 above did not arise: an unpaired edge still names a spawn, so a
tool result can still contradict it and `PARENT_CLAIM_CONTRADICTED` still
reaches the agent it should.

## What landed with the change

- `lineage_record.py` — `paired` on the `Edge` namedtuple and on the record,
  written only when False so the ordinary edge costs no bytes for it and a
  record written before the field existed reads as the pairing it was.
- `lineage_fold.py` — `fold_details` skips the spawn lookup on an unpaired
  edge, and `unpaired_spawn_types` plus `SessionLineage.pairing_is_forced`
  answer whether a sole candidate is a match or a remainder.
- `lineage_store.record_edge` — the `paired` parameter, and what it means.
- `agent_spawns.py` — the claim passes
  `len(candidates) == 1 and lineage.pairing_is_forced(agent_type)`, and the
  docstrings say what the claim is exact **about**.
- [[parentLineage]] — the sentence *a claim is exact whenever the unclaimed
  spawns agree on the spawner* names the parent only. Amend it to say the model
  and the name are not exact, and what they read instead.
- [[parentAgentIdCriteria]] — scenario 6 gains the model and the name, and a
  new scenario covers two same-type spawns in flight. It numbers to 16 today.
- [[spawnClaimMispairing]] — kept rather than deleted. Its TODO item is
  nested under [[codeReviewReport]] and so is ticked where it stands with its
  wording untouched, and that wording links here; the note records what was
  done instead.
- `logger/hook/agent_ids_test.py` — the test that built two candidates
  agreeing on the spawner and asserted only that the claim is not a guess now
  asserts the model and the name beside that flag, which is the assertion whose
  absence let both defects through the suite. Three more cover the swap, the
  healing after both tool results, and the pool still shrinking so a later
  child of the type takes its own spawn.
