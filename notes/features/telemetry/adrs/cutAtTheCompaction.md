---
type: decision
description: Why the panel's skills and `N files->tokens` figure are cut at a session's last compaction, how the `events.start_source` column stores that boundary from the `SessionStart` payload's `source` field, why a re-loaded skill returns on its own, why the agent rows are not cut, why the session line and each subagent's line print a grey `compacted 2×` counting that agent's own `compact` rows and what gives way to it, why the cut is still the session's, and why the click-through page still lists the dropped reads.
feature: telemetry
status: active
---

# The frame is cut at the last compaction

A compaction throws most of a session's context away. Until this decision the
frame kept drawing it: every skill the session had ever reached for, and a
`N files->tokens` figure summed over every read it had ever made. Over the ten
compacted sessions in the live database, 89.0% of the characters the panel was
billing had already been discarded — 8,888,341 of 9,991,230, across 1,244 of
1,454 reads, running 67% to 100% per session.

**The frame shows what the session still holds.** The skills and the read
totals are cut at the session's last compaction; everything before it comes off.

## The boundary is one column, written by a hook already registered

`SessionStart` fires again after every compaction with its `source` field set
to `compact` — one of `startup`, `resume`, `clear`, `compact`, `fork` and
`rewind`. That hook is already registered and already writes an `events` row
([[hooksAreUserWide]]), so the boundary needs no new hook, no new registration
and no transcript re-read: `events.start_source` stores what the payload said,
and the newest `compact` row's `at` is the cut. [[dataTypes]] holds the column.

The `PreCompact` event carries the same fact with more detail, and the
transcript's own `compact_boundary` record more still, but `PreCompact` is
registered nowhere and the transcript record is written **after** the hooks
fire — measured at 0.06 to 0.47 seconds after, over 20 boundaries — so neither
is reachable at the moment the boundary is needed.

`start_source` goes on the session's own row and never on the skill rows the
loader writes beside it ([[loaderLogsSkill]]). A compaction is one boundary,
not one per skill re-injected at it, and a boundary taken from the newest
`compact` row would otherwise land in the middle of that burst and cut half of
it away.

## A re-loaded skill comes back on its own

The loader writes a fresh row every time `SessionStart` fires, so cutting on
the rows themselves is self-healing: a skill re-injected after a compaction
reappears because its newest row is past the boundary, and one that is not
stays off the frame with no special case. In the three measured sessions where
the loader was registered, its rows landed 0 to 3 milliseconds after the
boundary row, which is what makes `at >= boundary` keep them; the two hooks are
separate processes and nothing guarantees that order, so a loader that won the
race by a millisecond would cost that skill its place on the frame until the
next compaction re-injects it.

Reads have no such mechanism — a file read before the compaction is simply
gone. The two halves are one aim but not one query.

## `ctx` was already right; the token figure was not

`ctx` is one call's prompt read off `usage`, so it falls on its own and nothing
has to notice a compaction ([[contextMeasuredReadsEstimated]]). That note's own
table called the token column *only ever grows* against `ctx`'s *falls when the
window is compacted*; this decision is the line that reopens. Both now fall,
and for the same reason.

## The agent rows are not cut

Kim named the files and the skills. Dropping an agent whose last word predates
the boundary would take 155 of 203 rows off the compacted frames, and whether a
session tree is a record of who ran or of who is still loaded is a separate
question nobody has answered. The tree keeps every agent; only its skills and
its read figures are cut.

## Each line counts its own agent's compactions

An agent that has compacted says so after its name —
`0ccf/notes compacted 2×` on the session line, `3f2a/Explore compacted 1×`
on a subagent's — the word grey like every unit and `2x` where box drawing
cannot encode. The count is that agent's `compact` rows: one per compaction,
since the loader's rows never carry a source, so it needs no column of its
own. An agent that never compacted prints nothing.

A subagent's compaction fires `SessionStart` too, and its row is filed under
the subagent: in the live database every one of the 107 rows of the
`compactions` table names the same agent as the `compact` row beside it. So
the rows are counted per `agent_id`. The session line's figures are the main
thread's, and so is its count — a session whose subagents alone compacted
prints none there. The `--search` list prints the session line's count
([[searchPicksSession]]), and each row of the stats view counts the
subagents in its group whose own count is above 0 ([[contextClickOpensStats]]).

The name gives way to the count on every line: the name is cut to make room,
and the count is dropped whole only when it does not fit beside the id, since
a cut count reads as a different one.

## The page keeps what the frame drops

The click-through page is the one surface where what a session actually spent
is still written down, so it lists every read the session ever made
([[truncatedIdLinks]]). A read the compaction dropped is marked `· dropped` and
dimmed rather than left out, under a sentence saying the summary above does not
count it. The summary itself is the frame's cut figure, so the page states the
difference instead of hiding it. Each compaction's context before and after is
on the page too, from a table of its own — [[compactionsInOwnTable]].
The stats view's read shares are taken over every read as well, since that
view counts every subagent the session ran ([[contextClickOpensStats]]).

## What is still open

- **The cut is the session's, not the agent's.** The boundary is the newest
  `compact` row whoever it names, so a subagent's compaction cuts the main
  thread's skills and `N files->tokens`, and every sibling's, though none of
  them compacted.
- **`cumulativeDroppedTokens`.** The `compact_boundary` record carries a
  session's running total of what compaction discarded — the one figure here
  that is measured rather than derived from a cut, and that no query produces.
- **The edge of the cut.** A read inside `preservedSegment` lived through the
  compaction but is dropped with the rest, because `file_reads` stores no
  message uuid to match `preservedMessages.uuids` against ([[dataTypes]]).

## Related
- [[compactionCriteria]] — the numbered scenarios this decision has to satisfy, and the test in `panel/` proving each
- [[contextMeasuredReadsEstimated]] — the `ctx` column this one now behaves like
- [[truncatedIdLinks]] — the page that keeps the dropped reads
- [[compactionsInOwnTable]] — the context either side of each compaction, which the page lists and the frame does not
- [[panelCountsEverySecond]] — why the cut is a query on every tick rather than a stored rollup
- [[dataTypes]] — `start_source`, and the rule that a database predating a column is replaced rather than altered
