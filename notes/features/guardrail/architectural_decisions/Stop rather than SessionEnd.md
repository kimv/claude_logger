---
type: decision
description: Why the guardrail compares the vault at the `Stop` hook rather than `SessionEnd` — only `Stop` can still refuse a turn.
feature: guardrail
status: active
---

# Stop rather than SessionEnd

The guardrail compares the vault at the `Stop` hook, not at `SessionEnd`.

[[TODO]] asked for "a Start+End hook". `SessionEnd` is the literal end, but it
cannot stop anything: by the time it runs the session is over, so a removed
TODO item would be reported to nobody and restored by nobody. It could only
write an obituary.

`Stop` fires when the main agent finishes a turn, and a `Stop` hook that exits 2
hands its stderr back to Claude and refuses to let the turn end. That is what
turns the rule from a report into a guardrail: the item is put back inside the
session that removed it, by the agent that removed it. The cost is that the
comparison runs on every turn rather than once, which is cheap — a walk of 25
files and one regex pass over `TODO.md`.

Two things keep the refusal from trapping a session. A payload carrying
`stop_hook_active` is already the result of this hook blocking once, so it is
logged and allowed through instead of blocking again. And any internal failure
exits 0, because nothing in this repo's hooks may disrupt a session — the same
rule the logging [[Hook]] follows.
