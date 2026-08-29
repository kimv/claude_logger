---
type: feature
feature: logger
status: active
---

# Logger

Python logging for the harness. Writes one row per entry to a SQLite table,
with no formatting stored — see [[A table rather than a log file]]. Reading it
back is `logger/log_tail.py`, which polls once a second and prints what the old
daily log file held, line for line. Code lives in `logger/`.

## Decisions
- [[A table rather than a log file]] — why SQLite, and what changed with it
- [[Model and effort as columns]] — why every row says what model wrote it and
  at what effort, which agent those two describe, and how an older `app.db` is
  brought up to the schema
- [[Log levels]] — the four values the `tag` column holds, why `--level` names
  a floor rather than one level, and why a file read is `DEBUG`

`log_tail.py` takes `--level` to drop everything below a floor on that scale;
`--level info` is the log without its file reads.

## Related
- [[Unknown log values]] — the `UNKNOWN_*` markers a row can hold, what each
  one means, and which renderings only look like gaps

No new unit tests get added to `logger/*_test.py` — see
[[E2E over unit tests]]. New coverage goes into [[Testing]]'s e2e suite.

## Open work
See [[loggerTODO]].
