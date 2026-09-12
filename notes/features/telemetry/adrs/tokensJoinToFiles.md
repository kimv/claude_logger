---
type: decision
description: Why the session panel writes `3 files->2.0M Op` with an arrow instead of a gutter between the files count and the token figure, why the token column is left-aligned as a result, and why the slack falls after its unit word so the `ctx` column still lines up.
feature: telemetry
status: active
---

# The token figure hangs off the files it cost

An agent's line reads `3 files->2.0M Op/xhi      383.4k ctx`. The four-space
gutter between the first two columns is an `->` instead, and only the gutter
before `ctx` remains.

## Two of the three columns are one fact

The files count and the token figure are the same reads counted twice — *these
files cost this much*. The third is not: `ctx` is recorded rather than
estimated, falls on a compaction, and must not be read against the figure
beside it ([[contextMeasuredReadsEstimated]]). Three evenly spaced columns said
the three were the same kind of thing. The arrow says which two belong
together and leaves the gutter to separate the one that does not.

## The arrow costs the token column its alignment

A right-aligned figure needs its padding on the left, which is exactly where
the arrow now is; `3 files->   2.0M` would put the space back and say nothing.
So the token column is left-aligned instead — the figure starts against the
arrow on every line, and the width the column reserved is spent after its unit
word rather than before its figure.

The `ctx` column is what that buys. Its width was already reserved by
`_fixed_width`, and moving the slack to the far side of the unit keeps the
reserve whole, so a column meant to be read down the frame still lines up while
the one joined to `files` no longer does. That is the right way round: the
token figure is read across, against the files it cost, and `ctx` is read down.

## Related
- [[telemetry]] — the feature this belongs to
- [[shortFigures]] — why the figures the arrow joins are four characters wide
- [[contextMeasuredReadsEstimated]] — why `ctx` is the column that stays apart
- [[effortBesideModel]] — the padding rule this changes the far end of
