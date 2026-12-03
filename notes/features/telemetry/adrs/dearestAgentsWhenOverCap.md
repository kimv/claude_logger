---
type: decision
description: Why a session tree holding more than five agents is drawn as its five dearest alone, flat under the session line and most expensive first, what ranks them, what the `… N more agents` line counts, and what the footer still says.
feature: telemetry
status: active
---

# The five dearest agents, then a count

A session tree with more than five agents draws the five with the largest token
figure and nothing else. They are drawn flat under the session line, most
expensive first, and a grey `… N more agents` under them counts the rest.
`panel/top_agents.py` makes the selection; `CAP` is the five.

```
1111/notes                    2 files  2,733,750 opus      null ctx
├─ 3f2a/Explore               2 files    400,000 sonnet    null ctx
├─ 5678/notes                 2 files    175,000 sonnet    null ctx
├─ 71bd/todo                  2 files     88,000 sonnet    null ctx
├─ 9b71/helper                2 files     87,500 sonnet    null ctx
└─ 04d1/runner                2 files     30,000 sonnet    null ctx
… 3 more agents

9 agents · 18 files · 795,250 sonnet · 2,733,750 opus · 30Aug26-15:07
```

A tree of five or fewer is untouched: it draws nested, in
[[oneTreePerSession]]'s order, exactly as before. So does a tree of any size
picked with `--search`, the one run with no cap — [[searchPicksSession]].

## The dearest, not the first

The panel answers what a session has spent and which agent spent it, so the
agents worth the five lines are the ones with the figures. Cutting the tree at
its first five would keep whichever agents happen to have read earliest, and a
session that spawns a dozen cheap searches before its expensive one would push
the answer off the frame.

Ranking is on **the figure the line prints**, not on characters: an opus
agent's chars go through its own constant before it ranks, so the column reads
top to bottom in the order the eye already reads it — [[costedByModelRan]]. An
agent with nothing measured ranks below every figure rather than as a zero, the
same refusal [[panelCountsEverySecond]] makes. Ties keep the tree's own order.

## Flat, because the selection already broke the tree

Selecting by cost cuts agents out of the middle of a tree: a dearest agent
whose parent was left out has nothing to hang under. Drawing the survivors
nested anyway would claim a lineage the selection has already broken, so a
truncated tree is drawn as one ranked list under the session and no deeper.

**The cost, stated rather than hidden:** while a tree is over the cap the panel
stops answering who spawned whom. The connectors under the session line are
drawn but say nothing, and the panel therefore has two shapes — a nested tree
under the cap, a flat leaderboard over it. That was chosen knowingly: on a tree
big enough to need cutting, the ranked figures are the answer being asked for
and the lineage is not.

An agent whose parent could not be resolved keeps its red `?`
([[orphanAgentPlacement]]); one merely re-hung by the cut gets no mark, because
the flat list claims no parent for any of its lines.

## The footer counts every agent, drawn or not

`9 agents` above is nine, and the family sums hold all nine agents' reads. The
frame's totals are settled in `panel/tree.py` before anything is cut, which is
what the height cut has always done — a count of what is on screen would make
the footer disagree with itself, since its token sums cannot be cut with the
lines.

## Two cuts, one line at the foot

The pane can still be shorter than a tree already cut to five. `_fit_height`
absorbs a tree's `… N more agents` when its own cut reaches it and adds that
count into its own, so a frame never carries two counts at its foot: three
agents left out by the cap and three more by the pane read as `… 6 more
agents`. See [[panelOwnsPane]] for the frame the cut happens inside.

Part of [[telemetry]].
