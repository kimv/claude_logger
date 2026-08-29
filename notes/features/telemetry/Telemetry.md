---
type: feature
description: How much context and how many tokens a session actually costs. The file read log is built — one `file_reads` row per read, with a per-model token estimate — and the OTEL route to a real per-turn figure is still open.
feature: telemetry
status: active
---

# Telemetry

How much context and how many tokens a session actually costs. The feature
exists because several items in [[TODO]] were all asking the same question from
different angles, and none of them belonged to [[Logger]], which records *what
happened* rather than *what it cost*.

## What is built: the file read log

Every file read a session makes writes a row to the `file_reads` table, beside
the `logs` table in the same database, carrying the session id, the agent id of
whoever read, the tool, the file, and an estimate of the file's cost in Sonnet
and in Opus tokens. Why it is a second table and not two more columns on the
log row is [[A read is measured in its own table]].

The read is recognised by the hook that already logs one — [[Hook]]'s
`PostToolUse` on Read, Grep, Glob and Bash — so nothing new fires. What is new
is `logger/hook/file_read.py`, which gets the file out of the call (a field for
Read, Grep and Glob; a cautious tokenisation of the command for Bash) and
prices it with `vault_doctor/token_estimate.py`, the same estimator
[[Vault-doctor]] reports note costs with. A read whose file cannot be measured
— a Glob, a Grep across a directory, a command this cannot pick a file out of —
records the read with NULL for both estimates rather than a guess.

Reading it back is `logger/file_read_tail.py`, which polls the way
`log_tail.py` does but prints a row as its values joined by `" | "` and nothing
else. It takes the session id as a required argument, since the table spans
every session that has ever run, and `--main-only` narrows it again to the main
thread's own reads:

```bash
python3 logger/file_read_tail.py <session id>
python3 logger/file_read_tail.py <session id> --from-start --main-only
```

Two things the estimate is not. It is the *whole file*, so a truncated Read or
a line-ranged `sed` is costed at more than actually entered the context — an
upper bound, which is the right side to budget from. And it is characters
divided by a constant rather than a real tokeniser:
[[Tokens estimated per character]].

## What is still open

- **On demand, per session.** The question is "how much context is this session
  using right now", not "how much did the project burn this month". The file
  read log answers part of it; a turn boundary measurement does not exist yet.
- **OTEL as the source.** Claude Code emits `claude_code.api_request` events
  with `input_tokens`, `output_tokens` and `cache_read_tokens` when
  `CLAUDE_CODE_ENABLE_TELEMETRY` is set; aggregating those by `session_id` is
  the cheapest route to a real number rather than an estimated one.
- **A budget, not a limit.** Keeping a session under ~120k is a habit to
  measure, not something to enforce in code.

Where this touches other features: [[Hook]] owns the trigger points a turn
boundary measurement would need, and [[Logger]] owns the `logs` table this one
sits beside.

## Decisions
- [[A read is measured in its own table]] — why `file_reads` is separate from `logs`, and why both rows are written

## Open work
See [[telemetryTODO]].
