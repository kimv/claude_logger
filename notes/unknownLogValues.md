---
type: guide
description: Every `UNKNOWN_*` marker an `events` or `file_reads` row can carry and the cause behind each one, covering parent agent id, model, effort, session name, agent name and skill name. Open it when the panel shows a red `?` or a red `??`, or a row holds a marker instead of a real value.
audience: claude
status: active
---

# Unknown log values

Every `UNKNOWN_*` marker a row can carry, and every reason it appears.
Cross-feature: the markers are written by [[hook]], the parent, model and
effort ones are resolved by [[agentIds]], and all of them are drawn by
[[telemetry]]'s panel — see [[unknownLogValues#How the markers print]].

The rule behind all of them: a field nothing observed is **named, never blanked
and never guessed** — a blank reads as a value, and a guess is
indistinguishable from a fact. Recorded in
[[modelEffortFromSpawn#Unobserved fields are named, not guessed]].

The names themselves are listed in [[dataTypes#Stored markers]], which is the
authority for what exists; this note is the authority for why each one appears.
Adding a marker means editing both.

**Whenever a new marker is added, or a new cause is found for one below, write
it here in the same change.** A marker whose causes are not written down turns
every appearance into a fresh investigation; that is the whole point of this
note.

## What is not an unknown

Neighbouring values mean something else, and reading one as a gap is the
mistake this section exists to prevent.

| Holds | Means |
| --- | --- |
| NULL in `parent_agent_id`, on the main thread's row | A genuine root: the main thread has no parent. Stored as SQL null, not as a marker. |
| `none` in `effort` | Observed, and there is none — the agent's model takes no effort parameter. Stored as `NO_EFFORT`, and the panel prints it. |
| NULL in `agent_name` | The agent has no name. The main thread of an ordinary session is the case: nothing in Claude Code names it unless the session was started with `--agent`. |
| NULL in `context_tokens` | Nothing has measured that agent's context yet. An integer column takes no marker; the panel prints `null` — [[contextMeasuredReadsEstimated]]. |
| NULL in `project` | The payload named no directory. The panel passes the row over, and draws no project line for a session with no other — [[projectAboveSession]]. |
| NULL in `file_reads.chars` | The read was not measured: the panel counts it in `+` and prints `null` when no read of that agent was. Never a zero — an empty output is a real `0`. Rare, since the response is what is measured and almost every call returns one — [[measureWhatReachedContext]]. |
| NULL in `parent_agent_id`, on a subagent's row | A fault, not a fact: the hook writes a marker for every parent it cannot resolve, so a subagent row with a null parent came from something else writing the table. The panel draws it under the session with a red `?` all the same — [[orphanAgentPlacement]]. |

## How the markers print

Every name in this note is the value a **column holds**. The panel stores
nothing shorter and prints none of them as written; it draws what each one
means:

| Stored | The panel shows |
| --- | --- |
| any of the three parent markers | the agent hangs under the session line with a red `?` after its id — which marker it was is in the table, not on the panel ([[orphanAgentPlacement]]) |
| `UNKNOWN_MODEL` | a red `??` where the two-letter model word goes: billed at the sonnet figure and flagged as a guess ([[costedByModelRan]]) |
| `UNKNOWN_EFFORT` | nothing — the unit word carries no `/effort`, the same as NULL ([[effortBesideModel]]) |
| `UNKNOWN_SESSION_NAME` | nothing after the session's id |
| `UNKNOWN_AGENT_NAME` | nothing where the name would go, the same as a NULL name. An agent whose every column is a gap — this marker, a parent marker, `UNKNOWN_MODEL`, no context, no skill, no read — gets no line at all ([[orphanAgentPlacement]]) |
| `UNKNOWN_SKILL_NAME` | as stored, on the yellow skills line |

Grepping the table means grepping the stored form.

## The parent markers: PARENT_CLAIM_NOT_FOUND, PARENT_CLAIM_CONTRADICTED, UNKNOWN_PARENT_AGENT_ID

Resolved in `panel/hook/identity.py`, constants in `panel/values.py`, all
three drawn as a red `?`. Only ever on a subagent's row — a payload with no
`agent_id` is the main thread and gets NULL instead. Each names a different
reason the lineage map holds no edge for this agent, or could not be read at
all, rather than one marker standing in for every cause — so the table itself
says which of the three happened instead of every occurrence reading as one
undifferentiated gap.

### PARENT_CLAIM_NOT_FOUND — "The claim found no match"

At `SubagentStart` the child looked for an unclaimed spawn of its own
`agent_type` and there was nothing to take. Causes, most common first:

1. **Nothing could see the spawn.** Claude Code's own internal agents are
   started without a `PreToolUse` on the `Agent` tool that any registerable hook
   sees, so no pending spawn is ever recorded. This is the expected, permanent
   case — see [[parentLineage]]. Two shapes are nearly all of it: a
   `workflow-subagent`, which is what a `Workflow` script's `agent()` calls
   store as, and an agent that never announced itself at all, which reads
   `UNKNOWN_AGENT_NAME` with it — [[unknownLogValues#UNKNOWN_AGENT_NAME]]. The
   second never fires `SubagentStart` either, so no claim is attempted and the
   marker lands for a reason the heading above does not name: the lineage holds
   no edge for that agent, which `resolve_parent_agent_id` answers the same way
   as a claim that found nothing.
2. **The skill loader's row beat the claim.** The loader hook and the logging
   hook both run at `SubagentStart`, in parallel, and a skill row written
   before the claim lands finds no edge. The agent's own `SubagentStart` row
   names the parent, so the panel still places it — [[loaderLogsSkill]].
3. Every matching spawn is already claimed, or the `agent_type` on the start
   payload differs from the `subagent_type` the `Agent` call named (a call
   naming none is recorded as `general-purpose`).
4. **The spawn was seen but not recorded.** `PreToolUse` carried no
   `tool_use_id`, or the record did not fit the 1024-byte cap, or the append
   failed.
5. **The map was not readable.** No `session_id` on the payload, the session's
   `.jsonl` pruned after two days, a half-written tail line skipped by the
   reader, or the writing and reading hooks disagreeing about the lineage root —
   `CLAUDE_HARNESS_LINEAGE_ROOT`, or a hook that never ran at all —
   [[hooksAreUserWide]].

These are not distinguished from each other in the marker: whatever the reason,
the lineage held no edge for the agent when its row was written, so
`resolve_parent_agent_id` reports the same "no match" rather than guessing
which of the five applies.

### PARENT_CLAIM_CONTRADICTED — "The claim was contradicted"

The fold in `panel/hook/lineage_fold.py` drops a claim whose spawn a later
tool result assigned to a different agent, so the agent that guessed wrong
reads unresolved rather than wrongly parented, and it remembers which agents
it dropped — which is what lets `resolve_parent_agent_id` tell this case apart
from PARENT_CLAIM_NOT_FOUND: a claim that happened and was proven wrong, rather
than one that never had anything to take.

An ambiguous claim is *not* this case: it records a real parent, and nothing
on `v2` marks it as unconfirmed.

### UNKNOWN_PARENT_AGENT_ID

The fallback when resolving the parent raises for a reason neither of the
above names — the `except Exception` in `resolve_parent_agent_id`, because a
hook may not disrupt a session.

## UNKNOWN_MODEL

Stored in the `model` column of any row. The column always describes the agent
in the `agent_id` column, so the cause depends on whether that is a subagent or
the main thread.

For a subagent, read back out of the lineage map:

1. **The tool result has not landed.** `tool_response.resolvedModel` is the
   authority and arrives with `PostToolUse`; for a foreground spawn that is
   after the child has started, and the spawn record has a model only if the
   call named one. A background spawn is usually answered first.
2. **The agent has no edge in the map, and no transcript of its own names a
   model** — every cause under the parent markers above. An edge with no model
   falls back to the newest assistant record of the subagent's own transcript,
   which is what names a `workflow-subagent`'s model; an agent Claude Code runs
   for its own purposes has no transcript, so it has an effort and no model.
3. **The model was dropped to fit the byte cap.** `model` is the first field
   `lineage_repository` drops when a record would exceed 1024 bytes.
4. **The tool result carried no `resolvedModel`**, or a non-dict
   `tool_response`.
5. **Anything raised** while reading the lineage, which answers with both fields
   unobserved.

For the main thread, read off the transcript at `transcript_path` —
[[mainThreadReadsTranscript]]:

6. **`SessionStart`: always, by construction.** It fires before any turn has
   been written, so there is no assistant record to read. The skill rows the
   skill loader hook writes are the same moment and the same cause —
   [[loaderLogsSkill]].
7. **The first tool call of a session.** The assistant record for that turn
   lands a moment after the hook fires, so the first skill or `Agent` row of a
   fresh session has nothing to read. Every row after it resolves.
8. **No `transcript_path` on the payload**, no file at it, or nothing in the
   tail that parses as an assistant record. The tail doubles from 256 KiB to
   8 MiB while it holds none, so one oversized tool result no longer causes
   this; a `<synthetic>` record — Claude Code's own usage-limit or API-error
   notice — is never read as a model or a context.
9. **The transcript format changed.** The path is documented; what is inside it
   is not. A record whose model no longer sits at `message.model`, or is no
   longer a string, answers nothing rather than raising.

## UNKNOWN_EFFORT

Stored in the `effort` column of any row. An effort is only ever read as the
firing agent's own, never as another agent's, which is what most of these
causes come down to. Which events carry one is `panel/hook/effort.py`:
`PreToolUse`, `PostToolUse`, `Stop` and `SubagentStop`, where an absent effort
is observed and reads `none`.

1. **`SubagentStart`: always.** It carries an id and an agent type and nothing
   else, nothing has observed the child's effort yet, and there is no earlier
   turn of its own to fall back on.
2. **`SessionStart`: always.** It carries no effort, and precedes every turn.
   So does every skill row written from that event by the skill loader hook —
   [[loaderLogsSkill]].
3. **A typed slash command before the first turn.** `UserPromptSubmit` carries
   no effort, so the transcript is what answers, and a session that has written
   no turn yet has nothing to say.
4. **`SubagentStop`: a fault.** By then the stop payload carries the child's
   own effort, or the detail record written from it does. The marker means
   neither landed: no `agent_id` on the stop payload, a failed append, a
   lineage root mismatch, or an exception. A model that takes no effort
   parameter is not this case — that is observed, and reads `none`.
5. **Anything raised** while resolving, which answers with both fields
   unobserved.

The payload evidence behind all of these is
[[modelEffortFromSpawn]] for a subagent and
[[mainThreadReadsTranscript]] for the main thread.

## UNKNOWN_SESSION_NAME

Stored in the `session_name` column of any row; the panel prints nothing for
it. The session is named from its transcript, or from a `session_title` on the
events that carry one — [[namesNotOnPayload]].

1. **The session has no generated title yet.** Claude Code writes the first
   `ai-title` record a turn or two in, so every row before that has nothing to
   read. This is the ordinary case, not a fault, and it is permanent for a
   headless run short enough to finish first.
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

Stored in the `agent_name` column, drawn as no name at all, and only ever on a
subagent's row — the main thread reads a quiet NULL instead, since it has no
name rather than an unobserved one.

A subagent falls back to the `agent_type` on its own payload when the `Agent`
call that spawned it named no name, which is almost every spawn. So this marker
means the payload carried no `agent_type` either. Causes, most common first:

1. **The agent's only observed event is a `SubagentStop` naming no type.**
   `_record_own_effort` in `panel/hook/spawns.py` writes that stop to the
   lineage as a `detail` record — an effort, with no spawn or edge beside it —
   so by the time the `events` row is written the name has neither an `Agent`
   call nor an `agent_type` to come from. A `SubagentStop` that *does* carry a
   type is not this case: a `workflow-subagent` is named from exactly that.
   Recognise it in the table by what the rows hold: one `events` row per agent,
   no `file_reads`, `UNKNOWN_MODEL` (that marker's second cause above) and an
   effort read off the stop payload, which is usually but not always the effort
   the main thread was running at. These are agents Claude Code runs for its
   own purposes; which ones is not observable from a hook, so the case is
   ordinary and permanent rather than a fault, the same as
   PARENT_CLAIM_NOT_FOUND cause 1. The panel draws no line for one and the
   footer does not count it — [[orphanAgentPlacement]]. They are **not** the turn's
   `stop_hook_summary` and `away_summary` records — those carry no agent id at
   all, and their per-session counts do not match.
2. **A `SubagentStart` payload with no `agent_type`.** Claude Code's hook input
   schema says it always carries one, so this is a schema change, or something
   other than Claude Code writing to the hook's stdin. Unlike cause 1 this one
   need not come with a red `?`: the start still claims a spawn of the default
   type, so the parent can resolve while the name does not. Never yet seen.
3. **Anything raised** while resolving.

The row where a name is *missed* rather than marked is a named subagent whose
`PreToolUse` on `Agent` was never observed — every cause listed under
PARENT_CLAIM_NOT_FOUND above. That agent reads its type instead of its name,
and nothing later corrects it: the `Agent` tool result names the child's id and
type and never its name.

## UNKNOWN_SKILL_NAME

In the `skill` column of the row `panel/hook/claude_hook.py` writes for a
`Skill` tool call whose `tool_input` carries no `skill`, or is absent or not a
dict. The skill's name is the whole point of that row, so the gap is spelled out
rather than left NULL, which would make the row read as an ordinary event.

A skill row written for a typed slash command never carries this marker: the
name is what identified the prompt as a skill in the first place, so a prompt
naming none produces no row at all — [[slashCommandIsSkill]]. Nor does one
written by the skill loader hook, which logs only the skills it found and
loaded — [[loaderLogsSkill]].

## Related

- [[dataTypes]] — the marker names as one table
- [[hook]] — what writes these rows, and what each one carries
- [[namesNotOnPayload]] — what a payload actually says about
  either name, and where each is read from instead
