---
type: todo
description: Why a writer loses its row when several migrate one database at once — sqlite_store._build reads PRAGMA table_info and runs ALTER TABLE ADD COLUMN with no transaction around them, the losing ALTER raises duplicate column name and _insert returns False — with the rate measured against the live logs schema, the window and the stagger that clears it, and the fixture a reproduction needs. Fixed by a BEGIN IMMEDIATE around _build, chosen in concurrentMigrationFixPlan.
feature: architecture
status: done
kind: bug
audience: claude
---

# A concurrent migration loses every row but one

`_build` in `logger/sqlite_store.py:69` asks the table which columns it has and
then adds the ones it lacks. Nothing holds those two statements together, so a
rival that migrates in between makes the `ALTER` raise `duplicate column name`,
`_insert`'s blanket `except Exception` returns False, and the row is gone.

[[codeReviewReport]] reasoned this out and called it *two hooks migrating the
same database at the same moment lose one of the rows*. Run, the failure is
larger than that and rarer. It fires in roughly two trials in three, and when
it fires **every writer but one loses its row** — the losers do not lose a race
so much as arrive after one that was already decided.

## `with connection:` is not a transaction here

`_build` reads and alters inside `with connection:`, which looks like it holds
them together and does not. Python's `sqlite3` opens an implicit transaction
only before `INSERT`, `UPDATE`, `DELETE` and `REPLACE`; the context manager, in
the [module's own words](https://docs.python.org/3/library/sqlite3.html#sqlite3-controlling-transactions),
"does not implicitly open a new transaction" — it commits or rolls back
whichever one is already open, and for DDL alone that is none. Probed on a real
`connect_for_writing` connection against a pre-`note` table:

```
isolation_level: ''
after enter  in_transaction: False
after CREATE in_transaction: False
after PRAGMA in_transaction: False present: ['id', 'name']
after ALTER  in_transaction: False
```

Every statement autocommits as it runs, so a rival sees the column appear in
the middle of `_build`.

## When it fires, exactly one row survives

Real interpreter launches, not `fork`, because a hook is `python3 <script>`
from scratch and forking would understate the jitter. One pre-migration
database per trial, against the live `logs` schema and the five columns
[[laterFilterDropsRows]] lists it as gaining, the processes started back to
back with no barrier:

| Hooks launched together | Trials | Trials that lost a row | Rows lost |
| --- | --- | --- | --- |
| 2 | 60 | 39 (65%) | 39 of 120 |
| 3 | 60 | 40 (67%) | 80 of 180 |
| 5 | 60 | 42 (70%) | 155 of 300 |

The outcome is bimodal rather than graded. A trial keeps either exactly one row
or every row, and almost nothing in between — 40 trials each, released together
from a gate rather than launched back to back:

| Writers | 1 row kept | an intermediate count | all kept |
| --- | --- | --- | --- |
| 2 | 25 of 40 | — | 15 of 40 |
| 3 | 23 of 40 | 2 of 40 | 15 of 40 |
| 5 | 31 of 40 | — | 9 of 40 |

Which of the two a trial gets is settled before any writer reaches its `ALTER`.
Once two writers have both read `table_info` before either alters, the second
is not in a race it could win: its `ALTER` waits on the write lock until the
winner has committed, so the column it is adding is always already there, and
every writer after the first loses. When the winner instead gets through all of
`_build` before a rival's first INSERT runs, that rival never enters `_build` at
all — its INSERT lands against the migrated table and the trial loses nothing.

### Measuring it needs the index in the fixture

A pre-migration database has to carry the table's index as well as its columns.
`_build` runs `create_index` ahead of the `table_info` read, so against a
fixture with no index both writers take the write lock there instead — which
serialises them before the `ALTER` and all but hides the defect. The same rig
measured 2 rows lost of 150 on an index-less fixture against 155 of 300 on this
one.

## How wide the window is

The interval a rival must not read inside runs from the winner's `PRAGMA
table_info` to its `ALTER` being committed. Over 200 runs — median **3.7 ms**,
p90 8.2 ms, max 80 ms. It is milliseconds rather than the 56 µs
[[spawnClaimMispairing]] measures for its read-then-append window, because what
sits inside this one is a WAL commit rather than a file append.

Two launches staggered by a fixed gap, 20 trials each:

| Gap between the launches | Trials that lost a row |
| --- | --- |
| 0 ms | 18 of 20 |
| 5 ms | 12 of 20 |
| 10 ms | 9 of 20 |
| 20 ms | 4 of 20 |
| 40 ms and beyond | 0 of 20 |

40 ms is about one interpreter startup, so two hooks more than a startup apart
do not collide.

## When it can fire at all

Only against a database on an older schema. The first `ALTER` to land ends it
for that table for good, so this is once per database per schema bump — and
that once is the moment a session's opening burst of hooks arrives.

The five `PostToolUse` and three `PreToolUse` entries in `.claude/settings.json`
are **not** the case, however they read in the file. Their matchers are disjoint
— `Agent`, `Read`, `Grep`, `Glob`, `Bash` — so one tool call fires one of them.
What actually overlaps is parallel subagents each firing their own hooks, two
sessions sharing one database, and a `Stop` or `SessionEnd` landing while a
subagent's hook writes.

`logs` and `file_reads` migrate independently, since `table_info` names one
table, so a writer to one never takes the other's row. They still contend for
the write lock, which the busy timeout covers.

## The loss is silent

`_insert` returns False, `Logger.log` hands that back, and every call site
drops it. [[laterFilterDropsRows]] lists the three `Logger.log` sites and the
same shape one layer down for `file_reads`, and makes the case for saying it on
stderr — the same ending reached from its own direction, and the one
[[readPathMigration]] describes from the read side.

## What was done

`_build` takes `BEGIN IMMEDIATE` before the `create_table` and commits after
the last ALTER, so the write lock is held from before the `table_info` read
until the columns that read decided on are in. A rival waits on the lock rather
than reading an answer about to go stale, and the busy timeout covers the wait.
[[concurrentMigrationFixPlan]] carries why that candidate and not the other two.

`sqlite_store_test.py` had no concurrency test of any kind and now pins this
one. Five writers connect, block on a line from stdin, and are released
together over a pre-migration database carrying its index — the same fixture
every number above was measured with, and the gate is what makes the losing
interleaving reliable rather than a matter of startup jitter. Against the
unfixed module it failed 6 runs of 6; against the fixed one it passed 10 of
10.
