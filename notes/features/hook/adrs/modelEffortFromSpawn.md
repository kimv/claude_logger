---
type: decision
description: Why a subagent's model and effort are carried through the lineage map from the `Agent` call that spawned it, rather than read off its own event.
feature: hook
status: active
---

# Model and effort come from the spawn

The subagent log lines say which model the subagent runs on and at what effort.
Neither is in the event that triggers them, so both are carried through the
lineage map — the same map that already answers the parent, described in
[[parentLineage]]. They arrive from different places, and
the effort does not arrive until the agent has finished.

## What the payloads actually carry

Checked against Claude Code 2.1.250 by running real sessions and dumping every
payload, not from the docs.

| Payload | Says |
| --- | --- |
| `SubagentStart` | `agent_id`, `agent_type`, `session_id`, `cwd`, `prompt_id`, `transcript_path` — and nothing else |
| `PreToolUse` on `Agent` | `tool_input.model`, the alias the call asked for, absent when the call named none; `effort.level`, **the spawner's** |
| `PostToolUse` on `Agent` | `tool_response.resolvedModel`, the full model id Claude Code settled on |
| `SubagentStop` | `effort.level`, the child's own, absent when its model takes none |

## The spawner's effort is not the child's

Claude Code puts an `effort.level` on the payload around the `Agent` call, and
it is tempting to read the child's effort off it. It is wrong. A `sonnet` parent
at `xhigh` spawning a `haiku` child would log `xhigh` for a child running at no
effort at all, because Haiku takes no effort parameter. Measured, in the child's
own `PreToolUse`:

```
Agent (spawner)  agent_id=None               effort={'level': 'xhigh'}
Bash (in child)  agent_id=a3b50380a25637db6  effort=None
```

Effort does inherit between agents on the same model — a `sonnet` child of a
`sonnet` parent reports the same level — which is exactly what makes the wrong
version look right in testing. So the spawner's effort is never recorded *as
the child's*. It is the spawner's own, and goes in the spawner's own row's
effort column, which is a different claim.

## The child's own effort comes from `SubagentStop`

`SubagentStop` carries the child's `effort.level`, and it is already a
registered hook, so confirming costs nothing extra. Two subagents from one
`sonnet` turn at `xhigh`:

```
SubagentStop  a0854bab… (sonnet)  effort={'level': 'xhigh'}
SubagentStop  aa159cb4… (haiku)   effort=None
```

That is written to the map as a `detail` record. `Subagent Start` therefore
reads `effort=UNKNOWN_EFFORT` — at that moment nothing has observed it — and
`Subagent Work Done` reads what the agent actually ran at.

An absent effort is recorded rather than skipped, as `NO_EFFORT`, because for a
model that takes no effort parameter "there is none" is the answer and not a
gap. It prints as `effort=none`, distinct from `effort=UNKNOWN_EFFORT`.

## The model is corrected when the tool result lands

`resolvedModel` is better than the alias — a full model id, present even when
the call named no model — but it arrives with the tool result. So the edge
records it when it comes and `fold_details` prefers it. A background spawn is
answered before its child starts, so `Subagent Start` often has it already; a
foreground one falls back to the alias.

This is the same claim-then-confirm shape as the parent, and for the same
reason.

## An agent with no spawn reads its own transcript

A `Workflow` script's agents are started with no `Agent` call any hook sees, so
the lineage never holds a model for them. Every subagent with a transcript
writes `message.model` on its own assistant records, so `identity` falls back
to `transcript.resolve_subagent` — the same file `context_tokens` already comes
from — whenever the lineage names none. The lineage still wins where it
answers: `resolvedModel` keeps a `[1m]` suffix the transcript drops.

## Unobserved fields are named, not guessed

`UNKNOWN_MODEL` and `UNKNOWN_EFFORT`, on the same argument as
`UNKNOWN_SKILL_NAME` and `UNKNOWN_PARENT_AGENT_ID`: a blank would read as a
value. Deciding that an unobserved effort should read as unknown rather than as
the spawner's inherited level was Kim's call.

## Where each of these ends up

The two a subagent's own row asks for — its model and its effort — are that
row's `model` and `effort` columns. `Subagent Spawned` is the exception: it
fires inside the spawner, so its columns are the spawner's and the child's
model stays in its message.
