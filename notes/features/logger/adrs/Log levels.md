---
type: decision
description: The four values the `tag` column holds, which event writes each one, and how the `--level` flag filters on them.
feature: logger
status: active
---

# Log levels

The `tag` column holds one of four levels, defined in `logger/log_levels.py` as
`LogLevel`:

| Level | What it means | Written by |
| --- | --- | --- |
| `DEBUG` | The harness recording something because it can, not because anyone asked | `File Read` |
| `INFO` | The shape of a session: opened, spawned, finished, ended. The default from `logs.config` | every other event |
| `WARN` | Worth a person's attention; nothing stopped | `Guardrail Violation`, when a command is refused |
| `ERROR` | The session did not carry on | `Guardrail Violation`, when the second failure stops the session |

The same title takes both levels, which is the point: `log_tail.py --level warn`
is every guardrail refusal, and `--level error` is only the sessions that were
handed back to Kim.

## The scale is severity, and it is a floor

The four are ordered quietest first, and that order is the whole definition:
`log_levels.rank` is an index into it. `log_tail.py --level warn` names a
**floor** — warnings and errors print, the rest are dropped — because the
question a person watching a log has is "show me this and anything worse".

The tag column has held free-form strings since before these four existed, so
a tag the scale cannot rank is never filtered away and never coloured. Hiding a
row because its tag is unrecognised would lose it silently, which is the one
outcome a log may not have.

A row below the floor is still read: `log_tail.py` advances its last-seen id
over it and only then decides whether to print. Raising the floor mid-session
therefore shows what happens next, not a replay of what was already skipped.

## Why a read is DEBUG

Reads outnumber everything else in the log put together, and none of them was
asked for — see [[A table rather than a log file]] for why the log is scanned
rather than read. Giving them a level of their own is what makes them
skippable, both by `--level` and by eye: `log_format.py` paints a `DEBUG`
title light blue, pale enough to recede, where every other title takes its
colour from the event.

That colour is a fallback, not an override. A title `TITLE_COLORS` names keeps
its own colour whatever the row's level, because an event given a colour was
given it to be found by — a `Guardrail Violation` stays red.

## Why a refusal is WARN and a stop is ERROR

A refusal fails nothing: the [[Guardrail]] did its job, the command did not run,
and the session carries on and fixes what the check reported. That is exactly
what `WARN` is for.

A stop is different in the one way this scale measures — the session did not
carry on. It ended, and it is waiting on Kim. `ERROR` was written into this
scale unused, so that a caller with a real failure would reach for a level
rather than invent a spelling of its own; this is the caller it was waiting
for.

## Related
- [[Logger]] — the feature these levels belong to
- [[Hook]] — which event is written at which level
