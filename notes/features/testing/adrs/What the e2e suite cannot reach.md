---
type: decision
description: The three things the end to end suite does not cover and why each is unreachable rather than merely unwritten — `log_format`'s indentation, the `Permission Request` event, and a subagent spawned with a name. Read it before assuming a gap in coverage is an oversight.
feature: testing
status: active
---

# What the e2e suite cannot reach

Three exemptions from [[Testing]], for different reasons. Indentation is
unreachable because of what the suite *reads*. The other two are unreachable
because of what a driven session *is*. All three are also exempt from the
unit-test ban in [[E2E over unit tests]], since no test of either kind
currently covers them.

## `log_format`'s indentation

[[Logger]]'s Formatter indents a row by how many agents spawned it, read off
`parent_agent_id` — but that only ever shows up in the printed line, and this
suite asserts on DB rows via `log_reader.py`, never on `log_tail.py`'s output.

That is now the only thing keeping it uncovered: the suite does spawn
subagents, so a depth-2 row exists to be indented, and the missing piece is an
assertion on rendered output rather than the sessions to produce it. Until
then, indentation has no automated coverage — verified by hand instead. The
item is open in [[testingTODO]].

## `Permission Request`

`PermissionRequest` is registered and logs a row like every other event — see
[[What each event's message carries]] — but this suite cannot cover it, and the
exemption is a fact about Claude Code rather than a gap in the suite.

The hook fires immediately before a permission **prompt** is shown, which only
an interactive session does. Six driven sessions on 2.1.251 were spent
establishing this, and none reached the hook:

- `--permission-mode default` and `dontAsk` deny before consulting it
- `auto` lets the classifier decide, so nothing is ever asked
- stream-json without an SDK `canUseTool` host auto-denies the same way

Claude Code's own wording for the bail is "Permission prompts are not available
in this context". A control run proved the registration itself works, so the
negatives are real, not a misconfiguration. `--permission-prompt-tool` would
give a headless session an answerer, but it is SDK-only and not a flag on this
CLI.

So it is verified by hand instead: run `python3 logger/log_tail.py`, trigger a
permission prompt in an interactive session, and watch the orange banner
arrive. Closing that gap needs a runner that can drive an interactive session —
see [[testingTODO]].

## A subagent spawned with a name

`agent_name` holds the name an `Agent` call gave its child, falling back to the
child's agent type — [[Session and agent names as columns]]. Only the fallback
is reachable here: the `name` parameter exists so a running agent can be
addressed with `SendMessage`, and a headless session does not get it. A driven
session on 2.1.251 was told in as many words to set `name` and answered that
the tool's schema has no such parameter, twice, on two wordings.

So the suite asserts the type on every subagent row, which is what a spawn
without a name produces and what every row this project logs will hold. The
named branch has no automated coverage at all: it was verified by replaying a
`PreToolUse` payload carrying `tool_input.name` through the hook by hand. It
becomes reachable the day a runner can drive a session that addresses agents,
which is the same runner [[What the e2e suite cannot reach#`Permission Request`]]
is waiting on. The item is open in [[testingTODO]].
