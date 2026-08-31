---
type: todo
description: Why every writer but one loses its row when several migrate one database at once — sqlite_store._build reads PRAGMA table_info and runs ALTER TABLE ADD COLUMN with no transaction around them, the losing ALTER raises duplicate column name and _insert returns False — with the measured window, the stagger that clears it, and two fixes measured at zero losses.
feature: architecture
status: open
kind: bug
audience: claude
---

# A concurrent migration loses every row but one

`_build` in `logger/sqlite_store.py:69` asks the table which columns it has and
then adds the ones it lacks. Nothing holds those two statements together, so a
rival that migrates in between makes the `ALTER` raise `duplicate column name`,
`_insert`'s blanket `except Exception` returns False, and the row is gone.

[[codeReviewReport]] reasoned this out and called it *two hooks migrating the
same database at the same moment lose one of the rows*. Run, it is worse on
both halves — **every writer but one loses its row**, and the loser does not
lose a race so much as arrive after one that was already decided.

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

## Every writer but one loses its row

Real interpreter launches, not `fork`, because a hook is `python3 <script>`
from scratch and forking would understate the jitter. One pre-migration
database per trial, the processes started back to back with no barrier:

| Hooks launched together | Trials | Trials that lost a row | Rows lost |
| --- | --- | --- | --- |
| 2 | 40 | 40 (100%) | 40 of 80 |
| 3 | 40 | 40 (100%) | 80 of 120 |
| 5 | 40 | 40 (100%) | 160 of 200 |

Exactly one row survives every trial, whichever process won the `ALTER`. The
loser is certain rather than likely, and the reason is the write lock — its
`ALTER` waits on the busy timeout until the winner has committed, so by the
time it runs the column it is adding is always already there. Once two writers
have both read `table_info` before either alters, the second one is not in a
race it could win.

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

## Fixing it

Not decided. SQLite has [no `ADD COLUMN IF NOT EXISTS`](https://www.sqlite.org/lang_altertable.html),
so `_build`'s ask-then-add stays and the question is only what holds the two
together. Its DDL *is* transactional — `BEGIN IMMEDIATE`, `ALTER`, `ROLLBACK`
leaves the column off — so both directions are open. Both measured at 30 trials
against today's 30 of 30:

| | 2 processes | 5 processes |
| --- | --- | --- |
| `insert` today | 30 of 30 lost | 30 of 30 lost |
| `BEGIN IMMEDIATE` around the read and the `ALTER` | 0 of 30 | 0 of 30 |
| retry the INSERT after a failed `_build` | 0 of 30 | 0 of 30 |

- **`BEGIN IMMEDIATE` around `_build`.** Takes the write lock before the
  `table_info` read, so a rival waits rather than reading an answer about to go
  stale, and the busy timeout already covers that wait. It fixes the race
  itself. The cost is that it needs the connection on `isolation_level=None`,
  which is a change to `connect_for_writing` and so to every writer in the
  harness rather than to this path.
- **Retry the INSERT after a failed `_build`.** A `_build` that raised because
  someone else did the work leaves the schema correct, so the INSERT that
  follows lands. Three lines in `_insert`, no connection change, and both
  existing failure tests still hold — verified, a schema that cannot build
  still returns False and `builds` is still 1, so `_build` is not re-run. It
  treats the symptom rather than the race, and costs one wasted INSERT when the
  schema genuinely cannot be built. It is also the shape the
  `sqlite_store.py:64` item wants, which asks for the INSERT to be re-run when
  the `OperationalError` was `database is locked`; settling both together is
  likely the smaller change.

[[laterFilterDropsRows]] proposes dropping the `later` filter so
`add_columns_missing_from` offers an ALTER for every declared column a file
lacks. That widens what goes through this loop rather than narrowing it, so it
makes this race reachable on more shapes of database than today's; the two want
settling together.

`sqlite_store_test.py` has no concurrency test of any kind. Both fixes are
pinnable with two launched processes over a pre-migration database, which is
what every number above was measured with.
