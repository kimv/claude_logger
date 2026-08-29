---
type: decision
description: Why the spawning test goes two levels down rather than one, and the repeated Main Agent Work Done row that writing it uncovered. Read it before changing the lineage scenario or anything that reasons about when a session finished.
feature: testing
status: active
---

# A grandchild proves what a child cannot

The spawning scenario in [[Testing]] goes two levels down — main spawns `A`,
`A` spawns `B` — rather than one, and the extra level is the whole reason it
exists. A child of the main thread only proves a parent can be resolved *at
all*: its answer is `---MAIN AGENT---`, a constant from
[[Marking the main agent]] that the code could return without consulting the
lineage map. A grandchild is the first case where the answer has to be a real
agent id, so it is the first that could fail quietly.

It is the automated proof of scenario 3 in
[[Parent agent id acceptance criteria]], and of scenario 5 alongside it, since
every row of an agent is checked rather than only its first.

It also rests on one assumption nothing else here tests: that a subagent's own
`Agent` call fires `PreToolUse` the same way the main thread's does. Without
that there is no edge to record and `B` would resolve to a marker. See
[[Parent lineage without the sidecar]] for what the map does with the edge once
it has it.

## A spawning session reports the main thread's turn done more than once

Found by writing this test rather than known beforehand. `Main Agent Work Done`
landed fourth in the first sonnet run — between the child's `Subagent Start`
and the child's own spawn, while the chain was still being built — and again at
the end of the run. The lifecycle scenario already counted it as "one or more",
but nothing had ever produced a second.

**Anything reasoning about when a session finished has to take the last one,
not the first**, and the suite now waits on `Session End` instead.
