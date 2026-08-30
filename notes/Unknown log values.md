---
type: guide
description: Every `UNKNOWN_*` marker a log row can carry and the cause behind each one, covering parent agent id, model, effort, skill name and session id. Open it when a log line shows a marker instead of a real value.
audience: claude
status: active
---

# Unknown log values

Every `UNKNOWN_*` marker a log line can carry, and every reason it appears.
Cross-feature: the markers are written by [[Hook]], the parent, model and
effort ones are resolved by [[Agent-ids]], and all of them are rendered by
[[Logger]] — the three that live in columns are printed in red, and short:
see [[Unknown log values#How the markers print]].

The rule behind all of them: a field nothing observed is **named, never blanked
and never guessed** — a blank reads as a value, and a guess is
indistinguishable from a fact. Recorded in
[[Model and effort come from the spawn#Unobserved fields are named, not guessed]].

The names themselves are listed in [[Data types#Stored markers and their short forms]], which is the authority for what exists;
this note is the authority for why each one appears. Adding a marker means
editing both.

**Whenever a new marker is added, or a new cause is found for one below, write
it here in the same change.** A marker whose causes are not written down turns
every appearance into a fresh investigation; that is the whole point of this
note.

## What is not an unknown

Three neighbouring renderings mean something else, and reading one as a gap is
the mistake this section exists to prevent.

| Reads | Means |
| --- | --- |
| `null`, grey, in the parent column | A genuine root: the main thread, which has no parent. Stored as SQL null, not as a marker. |
| `none`, in the effort column | Observed, and there is none — the agent's model takes no effort parameter. Stored as `NO_EFFORT`. |
| `null`, grey, in the model or effort column | The caller said nothing about them at all: an entry logged by hand, or a row written before the columns existed. Not a session event whose value went unobserved, which is the marker. |
| `null`, grey, in the agent name column | The agent has no name. The main thread of an ordinary session is the case: nothing in Claude Code names it unless the session was started with `--agent` — see [[Session and agent names as columns]]. A row predating the column reads the same. |
| `sion`, `gent`, red | The row itself is malformed: a stored null in a column that must never be null (`noSession` / `noAgent`, boxed to its last four characters — see [[Unknown log values#How the markers print]]). A logger bug, not an unobservable fact. |

## How the markers print

Every name in this note is the value a **column holds**. What a log line
**shows** is shorter, because `logger/log_format.py` maps each stored marker to
a short camelCase form before printing it. The mapping is `_SHORT_NAMES` there,
and it is one-way: nothing stores the short form, and a marker the map says
nothing about prints exactly as stored.

| Stored | Short form | Printed |
| --- | --- | --- |
| `UNKNOWN_PARENT_AGENT_ID` | `nullParent` | `rent` |
| `The claim found no match` | `noMatch` | `atch` |
| `The claim was contradicted` | `contradicted` | `cted` |
| `UNKNOWN_MODEL` | `nullModel` | `nullModel` |
| `UNKNOWN_EFFORT` | `nullEffort` | `nullEffort` |
| `UNKNOWN_SESSION_NAME` | `unnamed` | `unnamed` |
| `UNKNOWN_AGENT_NAME` | `unnamed` | `unnamed` |
| a null `session_id` / `agent_id` | `noSession` / `noAgent` | `sion` / `gent` |

The colours are unchanged: all of the above are red. `UNKNOWN_SKILL_NAME` and
`UNKNOWN_TOOL_NAME` sit in a message rather than a column, so nothing shortens
them and nothing paints them.

The reason is width. A stored marker is written to be unmistakable in a
database column, which makes it several times longer than the id or model it
stands next to, and the id line is positional rather than labelled, so the
longest thing on the line was always a gap.

The three id-shaped rows above — the parent markers and the two malformed-row
errors — go a step further: every box on the id line is cut to its last four
characters, the same rule a real agent, session or parent id gets, so the
short form here is only an intermediate step before that cut. `nullModel` and
`nullEffort` are not touched by it, since model and effort are not ids.
Grepping the log for a cause now means grepping for that final four-character
form; grepping the table still means the stored one.

The three parent markers reach a second column now — `file_reads.parent_agent_id`
— and a second reader with a rendering of its own. `logger/session_panel.py`
does not shorten them at all: an agent whose parent is any of the three is
drawn directly under the session with a red `?` beside it, and which marker it
was is spelled out in full on the page a click on that id opens. The panel is
the glance and the page is the detail — see
[[Where an agent with no parent hangs]].

## The parent markers: PARENT_CLAIM_NOT_FOUND, PARENT_CLAIM_CONTRADICTED, UNKNOWN_PARENT_AGENT_ID

Resolved in `logger/hook/agent_ids.py`, constants in `logger/log_store.py`,
all three printed red. Only ever on a subagent line — a payload with no
`agent_id` is the main thread and gets `null` instead. Each names a different
reason the lineage map holds no edge for this agent, or could not be read at
all, rather than one marker standing in for every cause — so the log itself
says which of the three happened instead of every occurrence reading as one
undifferentiated gap.

### PARENT_CLAIM_NOT_FOUND — "The claim found no match"

At `SubagentStart` the child looked for an unclaimed spawn of its own
`agent_type` and there was nothing to take. Causes, most common first:

1. **Nothing could see the spawn.** Claude Code's own internal agents are
   started without a `PreToolUse` on the `Agent` tool that any registerable hook
   sees, so no pending spawn is ever recorded. This is the expected, permanent
   case — see [[Parent lineage without the sidecar]].
2. Every matching spawn is already claimed, or the `agent_type` on the start
   payload differs from the `subagent_type` the `Agent` call named (a call
   naming none is recorded as `general-purpose`).
3. **The spawn was seen but not recorded.** `PreToolUse` carried no
   `tool_use_id`, or the record did not fit the 1024-byte cap, or the append
   failed.
4. **The map was not readable.** No `session_id` on the payload, the session's
   `.jsonl` pruned after two days, a half-written tail line skipped by the
   reader, or the writing and reading hooks disagreeing about the lineage root —
   `CLAUDE_HARNESS_LINEAGE_ROOT`, or a hook that never ran at all —
   [[Hook commands resolve the repo root themselves]].

These are not distinguished from each other in the marker: whatever the reason,
`_claim_pending_spawn` in `logger/hook/agent_ids.py` found no candidate, so
`resolve_parent_agent_id` reports the same "no match" rather than guessing
which of the four applies.

### PARENT_CLAIM_CONTRADICTED — "The claim was contradicted"

`lineage_store.fold_edges` drops a claim whose spawn a later tool result
assigned to a different agent, so the agent that guessed wrong reads
unresolved rather than wrongly parented. Deliberate — see
`lineage_store.contradicted_agents`, which is what lets
`resolve_parent_agent_id` tell this case apart from PARENT_CLAIM_NOT_FOUND: a
claim that happened and was proven wrong, rather than one that never had
anything to take.

An ambiguous claim is *not* this case: it logs a real parent and carries the
subtitle `unconfirmed parent — ambiguous spawn claim`.

### UNKNOWN_PARENT_AGENT_ID

The fallback when resolving the parent raises for a reason neither of the
above names — the `except Exception` in `resolve_parent_agent_id`, because a
hook may not disrupt a session.

## UNKNOWN_MODEL

Stored in the `model` column of any row, and in the `model=` part of a
`Subagent Spawned` message. The column always describes the agent in the
`agent_id` column, so the cause depends on whether that is a subagent or the
main thread — see [[Model and effort as columns]].

For a subagent, read back out of the lineage map:

1. **The tool result has not landed.** `tool_response.resolvedModel` is the
   authority and arrives with `PostToolUse`; for a foreground spawn that is
   after the child has started, and the spawn record has a model only if the
   call named one. A background spawn is usually answered first.
2. **The agent has no edge in the map** — every cause under the parent markers
   above. An agent known only from its own `detail` record has an effort but no
   model.
3. **The model was dropped to fit the byte cap.** `model` is the first field
   `lineage_store` drops when a record would exceed 1024 bytes.
4. **The tool result carried no `resolvedModel`**, or a non-dict
   `tool_response`.
5. **Anything raised** while reading the lineage, which answers with both fields
   unobserved.

For the main thread, read off the transcript at `transcript_path` —
[[The main thread reads its own transcript]]:

6. **`Session Start`: always, by construction.** It fires before any turn has
   been written, so there is no assistant record to read. The `Skill Triggered`
   rows the skill loader hook writes are the same moment and the same cause —
   [[A loaded skill is logged by the loader]].
7. **The first tool call of a session.** The assistant record for that turn
   lands a moment after the hook fires, so the first `Skill Triggered` or
   `Subagent Spawned` line of a fresh session has nothing to read. Every line
   after it resolves.
8. **No `transcript_path` on the payload**, no file at it, or nothing in the
   tail that parses as an assistant record.
9. **The transcript format changed.** The path is documented; what is inside it
   is not. A record whose model no longer sits at `message.model`, or is no
   longer a string, answers nothing rather than raising.

On a `Subagent Spawned` *message*, which is about the child rather than the row's
own agent, and is read off the `Agent` call being watched:

10. **The call named no model.** Claude Code then answers with the agent
    definition's or the parent's, and that resolution is not in this payload.
11. **The call was a `fork`.** A fork inherits the parent's model and any
    `model` argument is ignored, so the call's value is deliberately not read.
12. `tool_input` absent or not a dict.

## UNKNOWN_EFFORT

Stored in the `effort` column of any row, and in every `Subagent Spawned`
message. An effort is only ever read as the firing agent's own, never as
another agent's, which is what most of these causes come down to.

1. **`Subagent Spawned`'s message: always, by construction.** Only the child
   says what it ran at, and it says so on the way out. The `effort.level`
   sitting on the spawner's own payload is the *spawner's*, and goes in that
   row's column rather than in the message — a `sonnet` parent at `xhigh`
   spawning a `haiku` child would otherwise report `xhigh` for a child running
   at no effort at all.
2. **`Subagent Start`: always.** `SubagentStart` carries an id and an agent type
   and nothing else, nothing has observed the child's effort yet, and there is
   no earlier turn of its own to fall back on.
3. **`Session Start`: always.** It carries no effort, and precedes every turn.
   So does every `Skill Triggered` row written from that event by the skill
   loader hook — [[A loaded skill is logged by the loader]].
4. **`Session End` in a session that wrote no turn**, since the transcript is
   what answers an event carrying no effort of its own.
5. **`Subagent Work Done`: a fault.** By then the stop payload carries the
   child's own effort, or the detail record written from it does. The marker
   means neither landed: no `agent_id` on the stop payload, a failed append, a
   lineage root mismatch, or an exception. A model that takes no effort
   parameter is not this case — that is observed, and reads `none`.
6. **Anything raised** while resolving, which answers with both fields
   unobserved.

The payload evidence behind all of these is
[[Model and effort come from the spawn]] for a subagent and
[[The main thread reads its own transcript]] for the main thread.

## UNKNOWN_SESSION_NAME

Stored in the `session_name` column of any row, and printed `unnamed` in red.
The session is named from its transcript, or from a `session_title` on the two
events that carry one — [[Neither name is on the payload]].

1. **The session has no generated title yet.** Claude Code writes the first
   `ai-title` record a turn or two in, so every line before that has nothing to
   read. This is the ordinary case, not a fault, and it is permanent for a
   headless run short enough to finish first — which is every session the e2e
   suite drives.
2. **No `transcript_path` on the payload**, or no file at it.
3. **The naming records fell outside the tail.** They are re-appended as the
   session runs, so this needs a stretch longer than 256 kB, or 400 records,
   with no metadata block in it.
4. **The transcript format changed.** A record type or key renamed answers
   nothing rather than raising, the same as for the model.

A `session_title` on the payload cannot supply the missing case: it holds a
title set by hand and is empty for a session that only ever had a generated
one.

## UNKNOWN_AGENT_NAME

Stored in the `agent_name` column, printed `unnamed` in red, and only ever on a
subagent line — the main thread reads a quiet `null` instead, since it has no
name rather than an unobserved one.

A subagent falls back to the `agent_type` on its own payload when the `Agent`
call that spawned it named no name, which is almost every spawn. So this marker
means the payload carried no `agent_type` either, which Claude Code's hook input
schema says it always does inside a subagent: a schema change, or something
other than Claude Code writing to the hook's stdin. It also covers anything
raised while resolving.

The row where a name is *missed* rather than marked is a named subagent whose
`PreToolUse` on `Agent` was never observed — every cause listed under
PARENT_CLAIM_NOT_FOUND above. That agent reads its type instead of its name,
and nothing later corrects it: the `Agent` tool result names the child's id and
type and never its name.

## UNKNOWN_SKILL_NAME

On a `Skill Triggered` line, written by `logger/hook/claude_hook.py` when the
`Skill` tool call carries no `skill` parameter, or its `tool_input` is absent or
not a dict. The skill's name is the whole point of that line, so the gap is
spelled out rather than left to read as an ordinary message.

A `Skill Triggered` line written for a typed slash command never carries this
marker: the name is what identified the prompt as a skill in the first place, so
a prompt naming none produces no line at all —
[[A slash command is a skill only if one is on disk]]. Nor does one written by
the skill loader hook, which logs only the skills it found and loaded —
[[A loaded skill is logged by the loader]].

## UNKNOWN_TOOL_NAME

On a `Permission Request` line, written by `logger/hook/claude_hook.py` when the
payload carries no `tool_name`. Claude Code's hook input schema makes that field
required on a `PermissionRequest`, so this marker means the payload was not the
documented shape — a schema change, or something other than Claude Code writing
to the hook's stdin. Like `UNKNOWN_SKILL_NAME` it sits in a message rather than
a column, so it is not printed red.

A `Permission Request` whose message is `tool=<tool>` with nothing after it is
**not** a gap: the call's `tool_input` named none of the fields the line looks
for (`command`, `file_path`, `url`, `path`, `pattern`), which is the ordinary
case for an MCP tool. The tool was the question, and the tool is named.

## Related

- [[Data types]] — the marker names and short forms as one table
- [[Hook]] — what writes these lines, and what each one carries
- [[Model and effort as columns]] — why the last two live in columns rather
  than in a message, and which agent they describe
- [[Session and agent names as columns]] — why the two name columns exist, and
  why a nameless main thread is NULL rather than a marker
- [[Neither name is on the payload]] — what a payload actually says about
  either name, and where each is read from instead
- [[TODO]] — open: `UNKNOWN_SKILL_NAME` is the one left that does not print
  red, because it sits in a message rather than a column
