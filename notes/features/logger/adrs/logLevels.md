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
| `WARN` | Worth a person's attention; nothing stopped | nothing on `v2` |
| `ERROR` | The session did not carry on | nothing on `v2` |

The top two are defined and unwritten. They stay in the scale so a writer that
needs one has it to reach for, rather than the scale being widened after the
fact and every stored row meaning something slightly different.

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

## Related
- [[logger]] — the feature these levels belong to
- [[hook]] — which event is written at which level
