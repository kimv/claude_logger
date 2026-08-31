---
type: todo
description: What `table_schema.add_columns_missing_from` filtering on `later` costs, measured on each shape of database, why `later` is read in exactly one place, and where the discarded False from `Logger.log` and `file_read.record` could be heard.
feature: architecture
status: open
kind: bug
---

# Later filter drops rows

Refines the fourth item under [[codeReviewReport#2. Rows are written that no reader can ever see]], which called it "reasoned, not run". It has been run. Both halves hold, with one qualifier the finding leaves out and one measurement that decides the fix.

## The drop, run

A `weight` column added to `columns` and not to `later`, against a database the previous version left behind, inserted through the real `sqlite_store`:

```
weight added to `columns` alone:
  columns in the wild : ['colour', 'id', 'made_at']
  ALTERs offered      : []
  insert() returned   : False
  columns after       : ['colour', 'id', 'made_at']
  rows in the table   : 0

weight added to `columns` and `later`:
  columns in the wild : ['colour', 'id', 'made_at']
  ALTERs offered      : ['ALTER TABLE widgets ADD COLUMN weight INTEGER']
  insert() returned   : True
  columns after       : ['colour', 'id', 'made_at', 'weight']
  rows in the table   : 1
```

The retry path is what makes it permanent rather than momentary. `_insert` catches the `OperationalError`, runs `_build`, gets no ALTER, re-runs the same INSERT, fails again, and returns False — so every write to that table fails the same way for as long as the file exists.

**The qualifier: only a file that already exists.** A fresh database gets every declared column from `create_table`, so a forgotten `later` entry costs nothing until the code meets a file made before it. `logger/logs_output/app.db` today holds every column both schemas declare and generates no ALTER either way. The trap is armed, not sprung, which is what makes this a design fix rather than an outage.

## `later` is a sixth hand-kept list, and nothing checks it

`table_schema.py`'s own docstring is the case against this: the column list "used to be written five times over", four of them having to agree in order and the fifth in spelling, "and nothing checked any of it". `later` is a sixth, agreeing in spelling with `columns`, checked by nothing.

It was read in exactly one place when this was measured: `self.later` is assigned at `table_schema.py:52` and read at `table_schema.py:113`, the filter itself. [[readPathMigration]] has since shipped a second reader — `logger/schema_age.py` asks `PRAGMA table_info` and names the missing columns against `schema.later`, once in `missing_later_columns` and once in `later_columns_phrase`, so both readers can say a database is too old. The list is still checked by nothing, and it now has to be right for a message as well as for an ALTER.

## Dropping the filter, measured

`_build` runs `create_table` before it reads `table_info`, so `present` always holds every column the table was created with. That makes `declared - present` exactly "added since this file was made", which is what `later` is maintained by hand to say. The unfiltered version, run on each shape of file:

| The column added | Old file, empty | Old file, 3 rows | Fresh file |
| --- | --- | --- | --- |
| `weight INTEGER` | ALTER applied | ALTER applied | no ALTER offered |
| `weight INTEGER NOT NULL` | ALTER applied | `OperationalError: Cannot add a NOT NULL column with default value NULL` | no ALTER offered |

Five of the six cases need no filter to come out right. The sixth is the one the docstring already legislates for — "which is why every one of them must be nullable" — and it raises inside `_build`, which `_insert` catches, so it drops the row exactly as the current code does rather than worse. Nothing is lost by dropping the filter and one class of silent drop goes away.

## The discarded False

Three production call sites, all discarding it:

| Call site | What it drops |
| --- | --- |
| `logger/hook/claude_hook.py:484` | every `logs` row a session produces |
| `guardrail/commit_guard_hook.py:246` | the `GUARDRAIL_VIOLATION` row |
| `.claude/hooks/adhd-mode-session-start.py:154` | one `Skill Triggered` row per skill loaded |

`file_reads` has the same shape one layer down: `hook/file_read.py:152` returns the boolean and `claude_hook.py:538` drops it.

None of them may print to stdout — a hook's stdout is model context, which is `logger.py`'s stated reason nothing there echoes. stderr is free and already used for this: `.claude/hooks/adhd-mode-session-start.py:161` prints `_FAILURE_PREFIX` there when its own logging raises. A False is the same class of event as that exception and has nowhere to go today.

This half is the pattern the last item under [[codeReviewReport#What this says]] names — the hook rule that nothing may disrupt a session applied where the recovery path then fails invisibly. Fixing it here does not settle it there.

## Options

**The filter**

1. **Drop the `later` filter, keep the parameter for its docstring.** `add_columns_missing_from` returns an ALTER for every declared column the file lacks. One line, no behaviour change on any file in the wild, and the forgotten-`later` class of drop stops existing.
2. **Drop the parameter too.** No longer available as written: `schema_age.py` reads `schema.later` for the sentence both readers print, so dropping the attribute means giving that module another way to ask which columns were added since — and the docstring paragraph explaining why later columns must be nullable is worth keeping either way, since it currently hangs off the name.

**The discarded False**

3. **Say it on stderr at each call site.** Matches what `adhd-mode-session-start.py` already does with an exception, costs three lines, and needs no new mechanism.
4. **Return the False no further than `Logger.log` and make the logger say it.** One place instead of three, and the callers stay as they are — but it puts an I/O decision inside a class whose docstring says it does not print.
5. **Accept it.** Defensible if a failed write is judged unfixable from inside a hook anyway, but then it is closed as accepted and this note is the record of why.
