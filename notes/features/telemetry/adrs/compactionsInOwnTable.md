---
type: decision
description: Why the click-through page's `compacted <when> · context 272225 -> 57969` line per compaction is fed by a `compactions` table the hook fills from the transcript's `compact_boundary` record rather than derived from the `events` rows, what each figure measures — `compactMetadata.preTokens` before the arrow, the first call's prompt after it — when the row is written, why `boundary_uuid` is UNIQUE, why the boundary is searched for in the transcript's last 8 MiB rather than the shared 256 KiB tail, and which compactions get no row.
feature: telemetry
status: active
---

# Compactions get a table of their own

Under every agent that compacted, the click-through page says how full its
context was either side of each compaction, oldest first:

```text
compacted 18Sep26-14:26 · context 272225 -> 57969
```

The figures are spelled out, as every figure on the page is ([[shortFigures]]).
The frame does not print them.

## The `events` rows cannot say it

A stored context figure is whatever call was last in the transcript when some
hook happened to fire, and the `compact` row itself carries none. Over the 34
main-thread compactions in the live database, the first stored figure after the
boundary was not the first call's in 9 of them, up to 71,950 tokens out, and the
last stored figure before it was not the last call's in 5.

## Each figure is one Claude Code already wrote

**Before the arrow: `compactMetadata.preTokens`**, off the transcript's
`compact_boundary` record — Claude Code's own count of the context it
compacted. It runs 1,090 to 64,085 tokens above the last call's prompt, because
it also counts whatever arrived after that call measured it. That is what was
actually compacted, so it is what *before* means ([[measureWhatReachedContext]]).

**After the arrow: the first call after the boundary** — its prompt, measured
the way `ctx` is ([[contextMeasuredReadsEstimated]]). Not `postTokens`, which
ran 39,939 to 54,809 tokens below that call in every one of the 34, so it does
not say what the agent carried on with.

## Written late, once

The boundary record lands after every hook the compaction fires
([[cutAtTheCompaction]]), and the figure after the arrow exists only once the
next call returns, so no hook can write the row at the moment of the
compaction. Instead every event that writes an `events` row also offers the
compactions its agent's transcript now shows, each with a call after it.
`boundary_uuid` is UNIQUE: the first offer lands and every later one is
refused. A subagent's event reads the subagent's own transcript and files the
row under its id; the main thread's reader skips sidechain boundaries.

## Searched for further back than the tail

The first hook that writes an `events` row can come well after the
compaction: Claude Code writes its summary and re-attaches files, skills and
instructions after the boundary, and the first calls add their own thinking
and tool results. The shared 256 KiB tail every other reader uses
([[mainThreadReadsTranscript]]) had lost the boundary by then in 14 of 61
compactions, 264,816 to 2,070,824 bytes back. So the compaction reader
searches the transcript's last 8 MiB for the boundary's bytes and parses only
the lines naming one and those up to the first call after it — 2.4 to 4.9 ms
a hook on the largest transcripts on disk, and no parse at all when no
boundary is in reach.

Replayed against every transcript on disk, each cut at the first hook that
writes an `events` row after the first call, all 61 were captured with both
figures exact. Two more had no such hook after them.

## A table, not a column on `events`

A compaction is not an event. Its figures arrive on some later one — which,
depends on timing — and it must make one row however many hooks see it, which
a UNIQUE key on its own table gives for free. A new table is also created by
its first insert, where a new `events` column means replacing the database
([[dataTypes]]).

The frame's `compacted 2×` count and its cut still come from
`events.start_source` ([[cutAtTheCompaction]]).

## What gets no row

- **A compaction no call followed** — the session ended, or compacted again
  first. No call after it means no figure after the arrow.
- **A boundary more than 8 MiB back** by the time a hook records one; the
  furthest measured was 2,070,824 bytes.
- **Every compaction before this change.** Nothing backfills them.

## What is still open

- **The frame's count and the page can disagree.** 3 of the 37 `compact` rows
  in the live database are a subagent's compaction filed under the main agent,
  because the `SessionStart` payload names no agent. They inflate
  `compacted N×` and can move the cut; the page files the same compaction under
  the subagent.

## Related
- [[cutAtTheCompaction]] — the frame's cut and its `compacted 2×` count, which still read `events`
- [[compactionCriteria]] — scenarios 17 to 28, and the test in `panel/` proving each
- [[contextMeasuredReadsEstimated]] — the measure the figure after the arrow shares with `ctx`
- [[truncatedIdLinks]] — the page these lines are written on
- [[dataTypes]] — the `compactions` columns and the `Compaction` shape they read back as
