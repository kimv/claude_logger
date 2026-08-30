---
type: decision
description: Where the session panel draws an agent whose parent is a marker, a pre-migration NULL, an agent that read nothing, or a cycle — plus an agent seen only on a skill row — and why each of those is drawn rather than dropped.
feature: telemetry
status: active
---

# Where an agent with no parent hangs

`session_tree.py` builds the panel's tree from `file_reads`, and the skills
beside each agent from `logs` — see
[[Two tables, folded in Python rather than joined in SQL]]. Most rows place
themselves: the agent's parent is another agent with rows of its own, and it
hangs under it. Five cases do not, and each is a fact about the session rather
than an error, so each is drawn.

## The root is the session, and the session is the main thread

Every agent in a session descends from the main thread. A root line for the
session plus a separate line for the main thread would be the same node twice,
and would make the tree a level deeper than the thing it describes. So the root
line is the session id, and its numbers are the main thread's own reads. Its
direct subagents indent once, theirs twice.

The whole session's totals are a different number, and both are on the frame at
once: the session line carries the main thread's, and the footer carries every
agent's summed. A root reading 142 while the session read 194 is a misreading
waiting to happen.

## The main thread is found by its id, never by a NULL parent

`agent_id == MAIN_AGENT_ID` and nothing else. Testing the parent column as well
looks like belt and braces and is the opposite: every row written before
`file_reads` had that column holds NULL in it, so the extra condition would
fail on precisely the old data it appears to guard. See
[[Marking the main agent]] for why the marker exists.

## An unresolved parent hangs under the session, at depth one

A parent that is one of `UNRESOLVED_PARENT_MARKERS` means the agent has a
parent and the lineage map could not name it. It attaches directly under the
session.

That is `log_format._depth`'s rule, reused rather than re-derived, and its
reasoning carries over unchanged: per [[Unknown log values]] the dominant cause
by far is a subagent Claude Code started internally, which no registerable hook
ever saw spawn — the expected, permanent case for an ordinary child, not
evidence of extra depth.

A pre-migration NULL parent on an agent that is not the main thread says the
same thing, in a different way, and is treated the same way.

Both are marked, and the panel prints a red `?` beside them, so a placement the
tree guessed at never reads as one it knew. Which of the causes it was is on the
click-through page rather than the frame:
[[A truncated id links to the page that spells it out]].

## An agent that read nothing still gets a line

A subagent can spawn a subagent and read nothing itself. It has no rows, so
nothing about it is in the table except its id, in its child's parent column.

It gets a synthesised node under the session, with no reads. The alternatives
are both worse: dropping it loses its child's reads with it, and re-parenting
the child straight onto the session claims a depth that is not true. A
placeholder says the true thing — this agent exists, and it read nothing.

## An agent seen only on a skill row gets a line too

The skills come from the other table, so an agent can be in `logs` and not in
`file_reads` at all: it reached for a skill and read nothing. The `Skill` tool
loads `SKILL.md` itself rather than going through `Read`, so this is reachable
rather than hypothetical.

It gets the same synthesised node the case above gets, under the session, with
`null` for all three numbers rather than a `0` — nothing about its reads was
measured, which is not the same as measured and found to be nothing. Its parent
is not read off its `logs` row even though the column is there: the tree places
every agent from one table, and mixing a second table's answer in for some
agents and not others would make the shape of the tree depend on which table an
agent happened to be in.

## A cycle terminates

A corrupt lineage could give `a → b → a`. Each agent's parent chain is walked
with a visited set before it is attached, and a chain that does not reach the
session attaches to the session, marked unresolved. A panel that redraws once a
second must not be able to spin.

## Siblings sort by when they started

By the id of the first read anywhere in that branch — the order a person
watching saw those agents start. So a new agent appears below the ones already
there rather than pushing into the middle of a frame being redrawn every
second.

A branch with no reads anywhere in it — the skill-only agent above — sorts
last. Its `logs` id cannot be compared with the `file_reads` ids everything
else is ordered by: they are two sequences over two tables, and a number from
one says nothing about where it falls in the other. Last is the honest place
for an agent whose start this cannot compare, and it keeps such an agent from
being drawn above one that demonstrably started before it.

## What this cannot show

The tree knows readers, not agents. A subagent that read nothing, spawned
nothing and reached for no skill does not appear at all, because nothing in
either table records it. Counting subagents in the panel and in `log_tail.py`
can therefore give different answers, and the panel is not the one that is
wrong.

The footer's agent count is agents that read, not lines on the frame: a
synthesised node has no totals to sum, so it is drawn and not counted. That was
already true of an agent named as a parent and is now true of a skill-only one
as well.

## Related
- [[Telemetry]] — the feature this belongs to
- [[Agent-ids]] — where a parent agent id comes from in the first place
- [[Unknown log values]] — why each marker appears, cause by cause
- [[The panel counts the whole table every second]] — the rows this is handed
- [[Two tables, folded in Python rather than joined in SQL]] — where the skills beside each agent come from
