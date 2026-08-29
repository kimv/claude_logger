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
by a constant ([[Tokens estimated per character]]), from a file measured after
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
not want them ([[Log levels]]), and dropping a row is cheaper than losing the
ability to see one in place.

## A second table, in the same database

So `file_reads` holds one row per read, with `session_id` and `agent_id` on it
so a read traces to the exact agent that made it without a lookup — the same
two ids that make [[Agent-ids]] worth having.

It is a table rather than a database of its own for the reason `logs` is a
table rather than a file ([[A table rather than a log file]]): one file, one
WAL, one set of concurrency settings, and a question that can join the two if
it ever needs to. `sqlite_store.py` holds the connection handling both share.

The split follows the feature boundary [[Telemetry]] was created on. The log
narrates a session; this measures one, and the two answer separate questions
even when they describe the same event.

## Related
- [[Telemetry]] — the feature this belongs to
- [[Data types]] — the `file_reads` columns, as the authority states them
- [[Tokens estimated per character]] — what the estimate is, and is not
