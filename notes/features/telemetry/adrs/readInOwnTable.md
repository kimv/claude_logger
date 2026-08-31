---
type: decision
description: Why a file read writes a row to `file_reads` as well as its `logs` line, rather than the log row carrying the token estimate or the read moving out of the log entirely.
feature: telemetry
status: active
---

# A read is measured in its own table

A file read writes two rows: its `File Read` line in `logs`, unchanged, and a
second row in `file_reads` naming the file and estimating what it cost to read.
Three shapes were possible and this is the one taken.

## Not a column on the log row

The obvious cheap move is two more columns on `logs`, beside `model` and
`effort`. It was rejected because of what the log promises. `logs` stores facts
the harness observed — an event fired, an agent id was resolved, this many
bytes came back — and a token count is none of those. It is characters divided
by a constant ([[tokensPerCharacter]]), from a file measured after
the fact rather than from the call. Putting an estimate in a column beside
observations makes every row read as though it were the same kind of thing.

The two would also be NULL on every row that is not a read, which is most of
them.

## Not instead of the log line

Moving reads out of `logs` altogether reads well from the TODO — the reads are
the bulk of the table, and they are all DEBUG. It was rejected because the log
line does a job the measurement cannot: it puts the read *in order*, between
the skill that triggered it and the subagent that spawned next, at the right
indent for its depth. `--level info` already drops them for a reader who does
not want them ([[logLevels]]), and dropping a row is cheaper than losing the
ability to see one in place.

## A second table, in the same database

So `file_reads` holds one row per read, with `session_id` and `agent_id` on it
so a read traces to the exact agent that made it without a lookup — the same
two ids that make [[agentIds]] worth having.

It is a table rather than a database of its own for the reason `logs` is a
table rather than a file ([[tableNotLogFile]]): one file, one
WAL, one set of concurrency settings, and a question that can join the two if
it ever needs to. `sqlite_store.py` holds the connection handling both share.

The split follows the feature boundary [[telemetry]] was created on. The log
narrates a session; this measures one, and the two answer separate questions
even when they describe the same event.

## The parent agent id came later

The table shipped with `session_id` and `agent_id` and no parent. Two ids say
which agent read; a third is what lets those agents be arranged into a tree,
which is what [[panelOwnsPane]] draws — so `parent_agent_id` was added,
holding exactly what the `logs` column of the same name holds, resolved by the
same `agent_ids.resolve_parent_agent_id`.

Databases already existed without it, so it is migrated rather than refused:
`_LATER_COLUMNS` and an `ALTER`, the same treatment `logs` gives `model` and
`effort` ([[modelEffortColumns]]). One consequence is worth knowing,
because it looks like a bug. Until a hook writes once, every read of the table
fails on the missing column and comes back as no rows — so a panel opened on an
old database before any session has run since shows an empty session rather
than an error. Both readers say so rather than fixing it: the panel's empty
state names every later column of both tables, and `log_tail.py` asks
`PRAGMA table_info` once before its first poll and names the ones this file
actually lacks — `logger/schema_age.py`. Forcing the migration
from the reader was rejected outright: a reader taking a write lock on the file
a live session depends on is the one thing `sqlite_store.py` exists to prevent.

`file_read_tail.py` stores the column and does not print it. Its row is
documented as seven fields in a fixed order, and `cut -d'|' -f5` is the file;
an eighth field would break every caller for a value that tailer has no use for,
since a scrolling list of reads never has to know which agent spawned which.

## Related
- [[telemetry]] — the feature this belongs to
- [[dataTypes]] — the `file_reads` columns, as the authority states them
- [[tokensPerCharacter]] — what the estimate is, and is not
