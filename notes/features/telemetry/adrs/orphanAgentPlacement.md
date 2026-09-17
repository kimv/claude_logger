---
type: decision
description: Where the session panel draws an agent whose parent is a marker, a pre-migration NULL, an agent that read nothing, or a cycle — plus an agent seen only in `logs`, which hangs where its own rows say — and why each of those is drawn rather than dropped.
feature: telemetry
status: active
---

# Where an agent with no parent hangs

`session_tree.py` builds the panel's tree from `file_reads` where an agent has
read something and from `logs` where it has not, with everything beside each
agent — its skills, its model, its name, its context — coming from `logs` — see
[[foldInPython]]. Most rows place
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
[[markingMainAgent]] for why the marker exists.

## An unresolved parent hangs under the session, at depth one

A parent that is one of `UNRESOLVED_PARENT_MARKERS` means the agent has a
parent and the lineage map could not name it. It attaches directly under the
session.

That is `agent_lineage.depth_of`'s rule, shared with the log and the read
tailer rather than re-derived here, and its reasoning carries over unchanged:
per [[unknownLogValues]] the dominant cause by far is a subagent Claude Code
started internally, which no registerable hook ever saw spawn — the expected,
permanent case for an ordinary child, not evidence of extra depth.

A pre-migration NULL parent on an agent that is not the main thread says the
same thing, in a different way, and is treated the same way. The log used to
disagree, drawing such a row flush left like the main thread's;
[[nullParentReadsAsUnplaced]] settles it and names the module both now ask.

Both are marked, and the panel prints a red `?` beside them, so a placement the
tree guessed at never reads as one it knew. Which of the causes it was is on the
click-through page rather than the frame:
[[truncatedIdLinks]].

## An agent that read nothing still gets a line

A subagent can spawn a subagent and read nothing itself. It has no rows, so
nothing about it is in the table except its id, in its child's parent column.

It gets a synthesised node under the session, with no reads. The alternatives
are both worse: dropping it loses its child's reads with it, and re-parenting
the child straight onto the session claims a depth that is not true. A
placeholder says the true thing — this agent exists, and it read nothing.

## An agent seen only in `logs` gets a line, and hangs where its rows say

An agent can be in `logs` and not in `file_reads` at all — it has logged
something and read nothing. That is every agent for its first seconds, and it
stays that way for one that reached for a skill and read no file, since the
`Skill` tool loads `SKILL.md` itself rather than going through `Read`.

It gets a node with `null` for all three numbers rather than a `0` — nothing
about its reads was measured, which is not the same as measured and found to be
nothing. Its parent **is** read off its `logs` rows, which carry the same
parent column `file_reads` does, and it hangs under it like any other agent.

This reverses the rule that stood here before: that the tree should place every
agent from one table, because mixing a second table's answer in for some agents
and not others would make the shape depend on which table an agent happened to
be in. What that rule bought was determinism, and it is bought more cheaply by
ordering the two sources instead of refusing one — `file_reads` answers
wherever it can and `logs` answers only for agents it has no row for, so the
shape is fixed and adding the second source can only add agents, never move
one. What the rule cost was the whole first stretch of every agent's life:
until it read a file it was not on the tree, which is exactly the stretch a
person watching a session start is watching.

**One `logs`-only agent gets no line: the one whose every column is a gap.**
An unplaceable parent, no name, no model, no context and no skill is the single
typeless `SubagentStop` Claude Code fires for each agent it runs for its own
purposes — [[unknownLogValues#UNKNOWN_AGENT_NAME]]. One fires about every
fifteen seconds while a background subagent runs, so a session of three agents
drew twenty lines, seventeen of them `null` and `?` throughout. A real agent's
first row is a `SubagentStart` carrying its type, so it is named from its first
second and keeps its line. `tree._says_nothing` is the test; an agent another
one names as its parent is still synthesised, as the section above says.

The parent is settled the way the model and the name are, by
[[foldInPython]]'s fold: a row naming
a real parent beats one carrying a marker however late the marker arrived, and
between two that both name one the later wins.

An agent that has logged nothing at all and is known only because something
else named it as its parent is still synthesised under the session, as the
section above says. `logs` cannot help there — an agent with no rows has none
to ask.

The footer counts every agent with a line, these included. It used to count
only the ones with reads, which was invisible while such an agent was rare and
would now read `0 agents` under a frame showing two.

## A cycle terminates

A corrupt lineage could give `a → b → a`. Each agent's parent chain is walked
with a visited set before it is attached, and a chain that does not reach the
session attaches to the session, marked unresolved. A panel that redraws once a
second must not be able to spin.

The walk covers every claim the tree has, the `logs` ones included, and not the
reads alone. A cycle between two agents that have read nothing is still a
cycle, and a walk over the reads would step straight past it.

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

The footer's count and the token figures beside it are taken over different
populations. The count is lines on the frame; the sums are only the agents with
something to sum, and a synthesised node or a `logs`-only agent has nothing. So
the two do not divide into each other — an average taken off the footer has
agents in its denominator holding `null` for all three numbers. That is why
`_session_totals` takes the count from `_agents_drawn` as an argument rather
than deriving it from the rows it sums.

## Related
- [[telemetry]] — the feature this belongs to
- [[agentIds]] — where a parent agent id comes from in the first place
- [[unknownLogValues]] — why each marker appears, cause by cause
- [[panelCountsEverySecond]] — the rows this is handed
- [[foldInPython]] — where the skills under each agent come from
