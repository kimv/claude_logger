---
type: todo
description: Which of the three fixes for the concurrent migration to take, measured against the live logs schema over real interpreter launches — why BEGIN IMMEDIATE around _build is the one to land, why tolerating duplicate column name is the runner-up, and why retrying the INSERT is not a fix at all.
feature: architecture
status: open
kind: bug
audience: kim
---

# Fixing the concurrent migration

The defect is [[concurrentMigrationLoss]], which left the fix undecided between
three directions. This is the recommendation and what it rests on. The decision
is yours; the measurements are not.

## What the three measure

Against the live `logs` schema and the five columns it gains, 60 trials per
cell, real interpreter launches released together from a gate:

| | 2 writers | 3 writers | 5 writers |
| --- | --- | --- | --- |
| `insert` today | 35 of 120 lost | 76 of 180 | 147 of 300 |
| `BEGIN IMMEDIATE` around the read and the ALTERs | 0 of 120 | 0 of 180 | 0 of 300 |
| tolerate `duplicate column name` per ALTER | 0 of 120 | 0 of 180 | 0 of 300 |
| retry the INSERT after a failed `_build` | 2 of 120 | 4 of 180 | 4 of 300 |

All three leave both failure paths `sqlite_store_test.py` pins intact: a schema
that cannot build still returns False, and a row the table refuses still returns
False with `builds` at 1.

SQLite has [no `ADD COLUMN IF NOT EXISTS`](https://www.sqlite.org/lang_altertable.html),
so `_build`'s ask-then-add stays whichever is taken, and the question is only
what holds the read and the ALTERs together. Its DDL *is* transactional —
`BEGIN IMMEDIATE`, `ALTER`, `ROLLBACK` leaves the column off — so the
transaction is available.

## The recommendation

**Take `BEGIN IMMEDIATE` around `_build`.** It takes the write lock before the
`table_info` read, so a rival waits rather than reading an answer about to go
stale, and the busy timeout already covers that wait. It is the only one of the
three that fixes the race rather than recovering from it.

It costs about 4 ms at the median over five simultaneous writers, against 65 ms
of interpreter startup, on a path that runs once per database per schema bump.

It is also the only one that stays correct if [[laterFilterDropsRows]] widens
what `add_columns_missing_from` offers. That item proposes dropping the `later`
filter so an ALTER is offered for every declared column a file lacks, which
sends more shapes of database through this loop rather than fewer — covered by
construction here, and not by the other two.

### It needs no change to `connect_for_writing`

The connection `connect_for_writing` already returns takes `BEGIN IMMEDIATE` as
it stands. On Python 3.10.8 against SQLite 3.40.0 its `isolation_level` is `''`
and no implicit transaction is open when `_build` runs — DDL and PRAGMA open
none, and the first INSERT failed inside a `with` that rolled back — so the
explicit `BEGIN` is accepted, `in_transaction` goes True across the `ALTER`, and
both `COMMIT` and `ROLLBACK` behave. `isolation_level=None` is not needed, so
nothing outside `_build` is touched.

## Why not the other two

**Tolerating `duplicate column name` per ALTER** is equal on every measurement
and a slightly smaller change, and it states something true — a column a rival
already added is done, not a failure. It is second, not wrong. It covers exactly
that one error, where the transaction covers by construction whatever else
non-idempotent `_build` grows later.

**Retrying the INSERT after a failed `_build`** is not a fix. `logs` gains five
columns at once and `_build` stops at the first `ALTER` that raises, leaving the
four behind it unadded; the INSERT that follows fails on the next column still
missing and the row is lost anyway. Against a migration adding a single column
there is nothing left behind to fail on, so it measures at zero there and only
there — a fixture of one later column is what hides this.

It remains the shape the `sqlite_store.py:64` item wants, which asks for the
INSERT to be re-run when the `OperationalError` was `database is locked`. That
item is not settled by this one and still wants deciding on its own.

## What lands with the change

- `logger/sqlite_store.py:77` — `_build` takes `BEGIN IMMEDIATE` before the
  `create_table`, commits after the last `ALTER`, and rolls back on the way out
  of an exception. Six lines, and a docstring saying what the transaction is
  for, since the module docstring's account of `with connection:` is what made
  the gap easy to miss.
- `sqlite_store_test.py` — it has no concurrency test of any kind. The fix is
  pinnable with two launched processes over a pre-migration database **carrying
  its index**, which is what every number above was measured with; without the
  index both writers serialise on `create_index` ahead of the `ALTER` and the
  defect all but disappears.
- [[concurrentMigrationLoss]] — deleted with the bug, per the writing rules in
  [[notesStandards]].
