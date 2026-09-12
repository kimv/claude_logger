---
type: todo
description: Why the panel's files and token figures stay wrong after a chat compacts — `file_reads` is summed over the whole `session_id` with no cut, 89% of the characters billed to compacted sessions predate their last compact, and the `compact_boundary` transcript record and `PreCompact` hook event that could supply the cut.
feature: telemetry
status: open
kind: bug
---

# Reads outlive the compaction that dropped them

Spiked 12 Sep 2026 over 1,921 local transcripts and the live database. The
report was that the panel's data goes wrong once a chat compacts. It does, and
only one of its three number columns is affected.

## Which column is wrong

`ctx` is right. It is one call's prompt read off `usage`, so it falls on its own
— [[contextMeasuredReadsEstimated]] already says nothing has to notice a
compaction. At the 22 of 25 boundaries with a reading on both sides it falls by
37k to 299k tokens.

The `N files->tokens` figure beside it is wrong. `totals_by_agent` sums
`file_reads` `WHERE session_id = ?` with no cut of any kind, and a compaction
does not change the session id — all 25 boundaries sit inside one transcript
file under one unchanged `sessionId`. So every read a session ever made keeps
being billed, including the ones the compaction threw away.

Over the ten compacted sessions the live database holds:

| | reads | characters |
| --- | --- | --- |
| billed by the panel | 1,454 | 9,991,230 |
| predating the last compact | 1,244 | 8,888,341 |
| share no longer in context | 85.6% | **89.0%** |

Per session that share runs 67% to 100%. [[contextMeasuredReadsEstimated]]'s
own table calls the token column *only ever grows* against `ctx`'s *falls when
the window is compacted*, and that is the line this item reopens — it was
written before anyone measured what the gap does to a real compacted session.

## The transcript names exactly what survived

Each compaction writes two records, 25 of each locally:

- `type` `system`, `subtype` `compact_boundary`, carrying `compactMetadata` —
  `trigger` (18 manual, 7 auto), `preTokens`, `postTokens`,
  `cumulativeDroppedTokens`, `durationMs`, `preservedSegment` and
  `preservedMessages`.
- `type` `user` with `isCompactSummary` true, the summary itself.

`preservedMessages.uuids` lists the messages that lived through it — median 4,
minimum 1, maximum 15. `preTokens` runs 96k to 368k against `postTokens` of 4k
to 32k. A compaction keeps almost nothing, which is why the error is this large.

## Two sources for the cut, neither needing a new table

- **The timestamp.** `file_reads.at` against the boundary's own `timestamp` is a
  cut available today, with no schema change and no new hook. It is approximate
  at the edge, since a read inside `preservedSegment` is dropped with the rest.
- **A stored boundary.** `PreCompact` is a hook event Claude Code already fires,
  carrying `trigger` beside the ordinary `session_id`, `transcript_path` and
  `cwd` — [Hooks reference](https://docs.claude.com/en/docs/claude-code/hooks).
  It is registered nowhere in `~/.claude/settings.json`
  ([[hooksAreUserWide]]), so registering it and writing one row is what makes a
  boundary a stored fact the panel reads like every other, rather than the
  per-tick transcript re-read [[panelCountsEverySecond]] rules out.

Matching reads against `preservedMessages.uuids` would be exact, but `file_reads`
stores no uuid — [[dataTypes]] — so that is a column, not a query.

## Undecided

1. **Whether `cumulativeDroppedTokens` earns a column of its own.** It is the
   session's running total of what compaction discarded, already on every
   boundary and measured rather than estimated — the one figure here that no
   cut produces.
2. **Which boundary record the cut reads.** `compact_boundary` carries the
   richer metadata, but [[showOnlyWhatSurvived]] found the boundary already
   arriving at a registered hook, which costs less to reach.

What the column should say is no longer open. Kim set the aim in
[[showOnlyWhatSurvived]] — the frame shows what the session still holds, so the
total is cut at the last boundary and what the compaction dropped comes off it.
The click-through page is the one surface still arguing for the lifetime figure,
and that argument is made there.
