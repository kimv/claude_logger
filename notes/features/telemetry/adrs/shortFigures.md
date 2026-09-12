---
type: decision
description: Why every figure on the session panel is cut to `1.0k`, `383.4k`, `2.0M` and `1.0B` rather than printed in full with thousands separators, where the ladder stops, why 999,999 carries into `1.0M` instead of printing as `1000.0k`, and which surfaces keep the whole number.
feature: telemetry
status: active
---

# A figure above a thousand is cut to one decimal

`panel/short_number.py` prints a count below a thousand whole and everything
above it as one decimal and a scale letter: `1.0k`, `383.4k`, `2.0M`, `1.0B`.
Every figure on a frame goes through it — the files count, the token estimate
and the `ctx` column on an agent's line, and the counts and sums in the footer.

## Width is the thing a frame is short of

A panel shares a pane with whatever Kim is actually doing, and three columns of
`1,605,758` spend twenty-seven characters saying what `1.6M` says in four. The
label is what those characters come back to: [[truncatedIdLinks]] already cuts
an id to four characters and hangs the whole story off a click, and a figure
that fits leaves room for the agent name beside the id rather than an ellipsis.

Three significant digits is the whole of what a watched figure is read for —
whether this agent is the expensive one, and whether the session is near its
budget. The exact number is on the page behind the id, which has a table and no
width problem, so nothing is lost by cutting it here.

## The scale is taken only where the figure stays under a thousand of it

999,999 divided by a thousand rounds to `1000.0`, which is a figure one
character wider than the scale below it and reads as a thousand thousand. So
each scale is tried in turn and taken only when the rounded figure is under a
thousand of it: 999,999 falls through `k` and prints as `1.0M`. The ladder runs
to `B` so the function is total; a session reaching it is not a case anyone
expects, only one nothing has to handle specially.

## What keeps the whole number

The click-through page. `page.py` has its own `_number` and its own columns, and
spelling the figure out there is the same trade [[effortBesideModel]] makes
with the effort — the panel joins and cuts, the page splits and spells out.

## Related
- [[telemetry]] — the feature this belongs to
- [[tokensPerCharacter]] — where the token figure being cut here comes from
- [[truncatedIdLinks]] — the other half of the frame cut short, and the page both send a reader to
- [[tokensJoinToFiles]] — the `->` that ties two of these figures together
