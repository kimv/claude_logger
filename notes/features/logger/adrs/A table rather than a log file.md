---
type: decision
description: Why log entries go into a SQLite table rather than a daily coloured `.log` file, and what that changed.
feature: logger
status: active
---

# A table rather than a log file

Log entries go into a SQLite table, `logs` in `logger/logs_output/app.db`, one
column per field. They used to be appended as finished, coloured lines to a
daily `app_<ddMMMYY>.log`. Nothing prints a log line now except
`logger/log_tail.py`, which polls the table once a second.

## Why

The logger did two jobs at once: it decided what a line looked like, and it
wrote that line down. Everything downstream then had to undo the first job to
get at the second. [[Agent-ids]]'s live check stripped ANSI with a regex and
re-parsed the fields out of the line; the logger's own tests asserted on
embedded escape codes; "every entry for one session" was a grep.

A table stores what happened. How it reads is decided when it is read.

## What follows from it

- **SQLite, not a server.** Hooks are short-lived subprocesses that must never
  disrupt a session, and a database that has to be running is a database that
  can be down. `sqlite3` is in the standard library, so there is nothing to
  install either.
- **One database, nothing pruned.** No daily rotation and no retention sweep,
  unlike the lineage records in [[Agent-ids]], which do expire. Being able to
  ask a question that spans days is most of the reason for a table at all.
- **The colour comes from the title.** No colour is stored. `log_format.py`
  keys its palette on the title, which is a [[Hook]] event name, so a caller no
  longer passes a colour in.
- **The logger no longer echoes.** It writes rows and prints nothing. Run
  `log_tail.py` in a second terminal to watch a session, or to watch
  `logs_manual_tester.py`.
- **A missing value is a NULL.** The red `noSession` and the grey `null`
  are renderings, not data. The one exception is `UNKNOWN_PARENT_AGENT_ID`,
  stored literally, because "should have a parent, could not work out which" is
  a different fact from "has no parent".

## The one thing that bit

Switching a database into WAL mode needs an exclusive lock and, unlike an
ordinary statement, does not wait for the busy timeout — two hooks firing at
the same moment on a fresh database will have one of them refused outright with
`database is locked`. `log_store.py` reads the journal mode before setting it
and swallows the failure: whoever wins sets it for good, and a connection that
missed its turn still writes correctly. A concurrency test in
`log_store_test.py` is what found this, and is what would catch it coming back.
