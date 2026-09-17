---
type: decision
description: Why the session panel re-aggregates every poll on a fresh read-only connection instead of keeping a cursor and a running total, why `PRAGMA data_version` is the wrong tool here, and why a NULL estimate is never summed as a zero.
feature: telemetry
status: active
---

# The panel counts the whole table every second

`session_panel.py` polls once a second and needs, each time, one row per agent
in one session. Three decisions sit behind that being a single `GROUP BY`.

## A fresh connection per poll, which is also what makes it correct

Every other reader in this project opens a read-only connection, reads, and
closes it — `sqlite_store.read`'s shape. The panel does the same, and here that
is not merely consistency.

In WAL mode a reader pins an end mark at the last commit when its read
transaction begins, and that mark does not move for the life of the
transaction. A long-lived connection that leaks one — and Python leaks one
easily, since an implicit transaction only ends when the last cursor closes, so
a `for row in connection.execute(...): break` keeps it open — renders the same
numbers forever, with no error and no way to notice from the outside. It also
starves checkpointing, so the `-wal` file grows without bound. A connection
that lives for one query cannot have that bug.

One tick asks several questions of that connection, and Python opens no
transaction for a `SELECT`, so each one used to read its own moment: a hook
writing between two of them gave a frame whose agent rows and read totals
disagreed for a second. `sqlite.hold_snapshot` begins one read transaction
right after the connection opens, which pins every query of the tick to the
same end mark. It ends when the connection closes, a second later at most, so
it is not the long-lived transaction warned about above.

## `PRAGMA data_version` is right in general and wrong here

It is SQLite's own answer to this exact question — its documentation names
programs that display database content on screen — it sees commits from other
processes, and it costs well under a microsecond.

It is not used, because it only means anything on a connection that outlives
the poll, which is the connection shape rejected above, and it cannot advance
while a read transaction is open on that connection anyway. Buying a
microsecond by taking on the failure mode that silently freezes the panel is
the wrong trade.

## Re-aggregating rather than keeping a cursor

`file_read_tail.py` keeps a cursor because it prints each row once. The panel
prints a total, and a total recomputed from the rows cannot drift from them.

The cost is what makes that affordable. The whole aggregate, against this
table's schema and the `file_reads_by_session` index it already has, is under a
millisecond at five thousand rows; the live database holds a few hundred across
every session ever run, and the busiest single session about a hundred and
fifty. An incremental cursor only starts to win somewhere around seventy
thousand rows, which is a problem for a later note.

No new index either. `file_reads_by_session` is exactly this query's predicate.
A composite index on the agent as well would spare SQLite a temporary b-tree
over a handful of groups, and would cost a second index write on the hook path
— the one path in this project that must never slow a session down.

## A NULL is not a zero

`SUM()` skips NULLs. Three measured reads and two unmeasured ones sum to the
three, silently, as though the other two had cost nothing — the exact reading
`file_read_tail` prints `null` to prevent. So the query counts them:
`SUM(CASE WHEN sonnet_tokens IS NULL THEN 1 ELSE 0 END)`, one counter for both
models, since the two estimates are NULL together and never apart.

A total with unmeasured reads under it prints with a `+` — at least this much.
A total where nothing at all was measured stays NULL and prints `null`, because
`SUM()` over nothing but NULLs is itself NULL, and that is the right answer.

## The SQL does not decide which parent is real

The query groups by the agent *and* its parent, so one agent can come back as
several rows. That is deliberate: rows written before `file_reads` had a parent
column hold NULL, rows after hold whatever the lineage map could name at the
time, and an unresolved claim can resolve later in the same session. Choosing
between them is a judgement, and it lives in `agent_claims.py` where it can be
read — see [[orphanAgentPlacement]].

## Related
- [[telemetry]] — the feature this belongs to
- [[readInOwnTable]] — why `file_reads` exists at all
- [[orphanAgentPlacement]] — what is done with the groups this returns
- [[dataTypes]] — the columns, as the authority states them
