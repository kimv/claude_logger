---
type: feature
description: Python logging for the harness — one SQLite row per entry with no formatting stored, read back by `log_tail.py`. Covers the schema decisions, the four log levels, and how rows are queried.
feature: logger
status: active
---

# Logger

Python logging for the harness. Writes one row per entry to a SQLite table,
with no formatting stored — see [[tableNotLogFile]]. Reading it
back is `logger/log_tail.py`, which polls once a second and prints each new row
as three lines — [[projectOverview]] has the shape. Code lives in `logger/`.

## Decisions
- [[tableNotLogFile]] — why SQLite, and what changed with it
- [[modelEffortColumns]] — why every row says what model wrote it and
  at what effort, which agent those two describe, and how an older `app.db` is
  brought up to the schema
- [[sessionAgentNameColumns]] — why the session and the agent are
  also said in words beside their ids, and why a nameless main thread stores
  NULL rather than a marker
- [[logLevels]] — the four values the `tag` column holds, why `--level` names
  a floor rather than one level, and why a file read is `DEBUG`
- [[storesAreRepositories]] — why the two table modules get no repository
  layer over them, and what building one would have cost
- [[defaultLogTagUnvalidated]] — why `LogsConfig` does not check
  `default_log_tag` against the four levels, and what an off-scale tag does

`log_tail.py` takes `--level` to drop everything below a floor on that scale;
`--level info` is the log without its file reads.

## Related
- [[unknownLogValues]] — the `UNKNOWN_*` markers a row can hold, what each
  one means, and which renderings only look like gaps
- [[loggerRefactorPlan]] — the nineteen ordered steps that bring `logger/`
  and `logger/hook/` up to [[codeStandards]], and the seams not taken
- [[collapseTestPatterns]] — idea, undecided; collapse the logger tests
  into format patterns instead of one scenario each
- [[pythonLogger]] — the prompt this logger was built from, kept as a record
- [[agentIdsLogging]] — the prompt the three id columns were added from

No new unit tests get added to `logger/*_test.py` — see
[[e2eOverUnit]]. New coverage goes into [[testing]]'s e2e suite.

## Open work
See [[loggerTODO]].
