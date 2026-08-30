---
type: decision
description: What a hook payload actually says about the session's name and the agent's name, measured against Claude Code 2.1.251, and why both are read out of the transcript and the lineage map instead.
feature: hook
status: active
---

# Neither name is on the payload

The `session_name` and `agent_name` columns [[Session and agent names as columns]]
adds are filled from the transcript and the lineage map rather than from the
event that triggered the row, because no payload carries either name in a form
this project can rely on.

Measured against Claude Code 2.1.251 by reading its hook input schema out of
the bundle and by dumping every payload of real driven sessions — the same way
[[Model and effort come from the spawn]] was settled.

## What the payloads actually carry

| Payload | Says about a name |
| --- | --- |
| every event | `agent_type` — the agent's *type*, present whenever the hook fired inside a subagent, and on the main thread of a session started with `--agent` |
| `SessionStart`, `UserPromptSubmit` | `session_title`, and no other event carries the field at all |
| `PreToolUse` on `Agent` | `tool_input.name`, the name the call gave the child it is starting — the only place a subagent's own name is ever written, and absent from most sessions entirely |
| `SubagentStart`, `SubagentStop` | `agent_id` and `agent_type`, and no name |
| `PostToolUse` on `Agent` | `tool_response.agentId` and `agentType`, and no name |

## `session_title` is the custom title only

The field is populated from Claude Code's `currentSessionTitle`, which holds a
title set by hand — `/rename`, or a hook's own `sessionTitle` output — and
never falls back to `currentSessionAiTitle`, the generated title the interface
shows. Measured: a fresh session's payloads carry no `session_title`; injecting
an `ai-title` record and resuming still carries none; a `SessionStart` hook that
returns `sessionTitle` puts that value on the next `UserPromptSubmit`.

Across 320 transcripts of this project, 165 held a generated title and none held
a custom one. So the field would have been empty on every row ever logged here,
which is why the transcript is the source and the payload only the override on
the two events that carry it.

## So each name comes from where Claude Code writes it down

    session name   the transcript's `custom-title` and `ai-title` records,
                   preferring the first — the order Claude Code displays them
                   in. `session_title` wins on the two events that carry it,
                   being the more current of the two.
    agent name     for a subagent, `tool_input.name` off the `Agent` call,
                   carried on the spawn record in the lineage map the way the
                   model already is; for the main thread, the transcript's
                   `agent-name` record, which only an `--agent` session has.
    agent type     the fallback for both, and the one of the three that is on
                   the payload.

Reading the titles out of the transcript is cheap for a reason worth writing
down: Claude Code **re-appends** the metadata records as a session runs rather
than writing them once at the top. On a 649 kB transcript the `ai-title` record
appeared fourteen times, the last one 99% of the way through the file, so the
same bounded tail [[The main thread reads its own transcript]] already reads
reaches them. A row asks that tail two questions now, so it is memoised for the
life of the hook process, which handles one payload and exits.

## In practice, `agent_name` is the agent type

`name` is not on the `Agent` tool in every session. It exists so a running
agent can be addressed with `SendMessage`, and a session that cannot address
agents does not get the parameter: a driven headless session was told in as
many words to set it and answered that the tool's schema has no such field.

So the spawn's name is a path worth carrying — it costs one optional field on a
record that already exists, and there is nowhere else it could ever be read —
but the value in the column will be the agent type on almost every row this
project logs. That is the fallback working, not a gap, which is why it stores
the type rather than a marker.

A subagent's name is also on the spawn and nowhere else: the `Agent` tool hands
back the child's id and type and never the name the call chose. So a spawn
whose `PreToolUse` was never observed leaves that child known by its type, and
nothing corrects it later the way a tool result corrects the model. Claude
Code's own internal agents are the permanent case, the same ones that read
`PARENT_CLAIM_NOT_FOUND` for a parent.

Being unreachable from a headless run also puts the named spawn among
[[What the e2e suite cannot reach]].
