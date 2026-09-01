---
type: todo
description: What a pre-`later` database actually does to every log_store and file_read_store read, why migrating from the reader is already rejected, and the two messages that closed the two gaps that were genuinely left.
feature: architecture
status: done
kind: bug
---

# Read path migration

Refines the second finding in [[codeReviewReport#1. Rows are written that no reader can ever see]]. Both halves of that finding are wrong, and the fix it implies was settled against in [[readInOwnTable]]. What is left is smaller and is about what a reader *says*, not about when the schema is migrated.

## The window closes on the first write

The finding says `read_since` returns the fallback "for ever". It does not. One `append` to the table runs `_build`, the ALTER lands, and every reader recovers on the next call — which is what [[readInOwnTable]] already states as "until a hook writes once". Reproduced against a hand-built pre-`later` `logs` holding one row:

```
read_since        FALLBACK []          ->  append -> True  ->  ok  [Entry(id=1, ...)]
models_by_agent   FALLBACK []          ->                      ok  [AgentModel(...)]
```

"For ever" is only true of a database nothing will ever write to again — an archived file, or `log_tail.py --db <old file>` on a machine where no session is running. That is a real case, but it is not the ordinary one the finding describes.

## The panel does not work beside it

The finding's contrast — the tailer blank while the panel works — does not hold either. Four of the panel's own reads name a `later` column and fall back with the tailer:

| Reads on a pre-`later` database | `logs` | `file_reads` |
| --- | --- | --- |
| Falls back | `read_since`, `models_by_agent`, `efforts_by_agent`, `names_by_agent`, `context_by_agent` | `read_since`, `totals_by_agent`, `reads_by_agent` |
| Still answers | `latest_id`, `messages_by_agent`, `sessions_active_since`, `agents_by_session` | `latest_id`, `sessions_active_since` |

`agents_by_session` surviving is what makes it look like the panel works: agents are still placed, so a frame is drawn, but every one of them is missing its model, effort, name and context. A half-populated frame with no marker is worse than the blank tailer beside it, because nothing about it says a column is missing rather than never written — the three way distinction in [[unknownLogValues]] cannot tell those apart when the column itself is absent.

## Migrating from the reader is already rejected

[[readInOwnTable]] settles it: a reader taking a write lock on the file a live session depends on is the one thing `sqlite_store.py` exists to prevent. That is the decision, and this finding does not reopen it.

What it does not rule out is the reader *detecting* the old schema. `PRAGMA table_info` and `PRAGMA user_version` both answer on a read-only connection — verified against sqlite 3.40.0 — while `ALTER` on that same connection raises `attempt to write a readonly database`. So a reader can know it is on an old schema and say so, without writing a byte.

The wider practice is no help here. [Migrate on open, keyed on `PRAGMA user_version`](https://sqlite.org/pragma.html), is the standard answer, and it assumes the opener may write. This project's readers may not, which is why the ordinary answer is unavailable and the question is what to print instead.

## What was left

1. `log_tail.py`'s `follow` has no empty state at all. On an old database it prints nothing and keeps polling, where the panel prints `_NOTHING_YET`. That is the whole of the reported symptom.
2. `_NOTHING_YET` names only "the parent agent id column" — one of `file_reads`'s three later columns — and nothing about `logs`'s five. A panel blank because `model` is missing explains itself with the wrong cause.

Both are messages rather than migrations, so neither touches the decision above.

## What was done

Both, as two messages, in `logger/schema_age.py` — one module for whether a database predates a table's later columns and for how a reader says so. Nothing migrates; the rejection above stands.

- `log_tail.py` asks `PRAGMA table_info` once, before the first poll, and prints the columns this database is actually missing:

  > This database predates `logs`'s model, effort, session_name, agent_name, context_tokens, so every read of that table comes back empty until a live session writes to it once, which migrates it.

  Once rather than per poll: the fact cannot change until a session writes, and a line repeated every second is the log the script exists to print.
- `_NOTHING_YET` in `session_panel.py` names every later column of both tables, generated from `log_store.SCHEMA.later` and `file_read_store.SCHEMA.later` rather than written out, so the sentence cannot go stale the way it did when `logs` grew five columns of its own. It stays a disjunction — the panel prints it on the way out without having asked the file which of the two causes it is.

The third option, leaving the tailer silent, was not taken: one read-only `PRAGMA` per run is cheaper than the symptom it explains.

Tests are `logger/schema_age_test.py` (an old `logs`, an old `file_reads`, a current table, an absent file and an absent table), plus one in `logger/log_tail_test.py` that pins the notice against a hand-built old database whose row prints nothing, and one in `logger/session_panel_test.py` that pins every later column of both tables into the panel's message.
