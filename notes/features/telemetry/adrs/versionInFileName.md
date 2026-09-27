---
type: decision
description: What a change to a declared table's columns has to come with — `VERSION` raised in `panel/repository/schema_version.py`, which names the database file `panel.db` and then `panel-v2.db`, and the shape recorded in `schema_version_test.py` — why the earlier file is neither altered nor renamed, and the yellow line the panel draws while a database of another version is being written. Open it before adding, renaming or retyping a column.
feature: telemetry
status: active
---

# The database's file name states the schema version

`panel/repository/schema_version.py` holds `VERSION` and the file name it
gives the database, which `panel/config.py` puts in `db_path()`:

| `VERSION` | File |
| --- | --- |
| 1 | `panel.db` |
| 2 and up | `panel-v2.db`, `panel-v3.db`, and so on |

A release that declares a table in another shape writes a file no earlier
release wrote. The earlier file is never opened, altered, renamed or deleted.

## Changing a table

1. Change its `TableSchema`.
2. Raise `VERSION` by one.
3. In `panel/repository/schema_version_test.py`, record every table's shape
   under the new number in `RECORDED`. The earlier numbers stay as they are.
4. Change the table in [[dataTypes]].

A new table is steps 3 and 4 alone, recorded under the current number, since
its first insert builds it.

That test fails until the version and the record agree with the declaration,
and its message names the step. It collects every `TableSchema` a module of
`panel/repository/` declares, so a repository added later is held to it too. A
shape is the columns in order, each with its type, and the index.

## What the version prevents

An INSERT names its columns. Against a table that lacks one it fails, the retry
runs `CREATE TABLE IF NOT EXISTS`, which leaves a table that exists as it is,
and the second INSERT fails the same way. A hook never raises, so the row is
dropped and nothing is printed.

## The earlier file is not altered

A session that outlives a plugin update keeps running the hooks it loaded until
`/reload-plugins` or its next launch, and writes the earlier shape all that
time. One file cannot hold both shapes; two files can.

## Nor renamed

Hooks of several sessions and the panel open the database at any moment, and a
file renamed while open shares its `-wal` with whatever takes its name — SQLite
lists it among the ways to corrupt a database
(<https://www.sqlite.org/howtocorrupt.html>, 2.5).

## Nor stamped inside

A stamp in the file has to be read before each write. The name costs the hook
nothing: no statement, and no import, which is why `schema_version.py` has
none.

## What it costs

The panel reads one file, so what an earlier version recorded is not drawn
after an update, and the earlier file stays on disk until it is deleted by
hand.

## The panel says when another version is being written

| Beside the watched file | Who writes it | The line |
| --- | --- | --- |
| a later version's | sessions on a release later than this panel's | `Restart this panel: sessions on a newer release write panel-v2.db instead` |
| an earlier version's | sessions started before the update | `Run /reload-plugins in sessions from before the update: they write panel.db` |

`panel/other_versions.py` finds them once a tick: the files in the watched
database's directory whose name states another version, and which changed
inside `--window` minutes. The later of the file's own change and its `-wal`'s
counts, since a write reaches the file only at a checkpoint. A `--db` whose
name states no version is compared with nothing.

`panel/version_notice.py` words the line, yellow and led by what to do, since a
narrow pane cuts the end. It sits under the usage row, takes a line from the
trees, and a change in it alone repaints the frame. With nothing to draw on the
way out, it is printed above the reason.

Part of [[telemetry]]. Where the file is kept is [[perUserDataFolder]].
