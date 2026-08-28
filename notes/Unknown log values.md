---
type: guide
audience: claude
status: active
---

# Unknown log values

Every `UNKNOWN_*` marker a log line can carry, and every reason it appears.
Cross-feature: the markers are written by [[Hook]], the parent one is resolved
by [[Agent-ids]], and all of them are rendered by [[Logger]].

The rule behind all of them: a field nothing observed is **named, never blanked
and never guessed** — a blank reads as a value, and a guess is
indistinguishable from a fact. Recorded in
[[Model and effort come from the spawn#Unobserved fields are named, not guessed]].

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
| `effort=none` | Observed, and there is none — the agent's model takes no effort parameter. Stored as `NO_EFFORT`. |
| `ERROR_MISSING_SESSION_ID`, `ERROR_MISSING_AGENT_ID` | The row itself is malformed: a stored null in a column that must never be null. A logger bug, not an unobservable fact. |

## UNKNOWN_PARENT_AGENT_ID

Resolved in `logger/hook/agent_ids.py`, constant in `logger/log_store.py`,
printed red. Only ever on a subagent line — a payload with no `agent_id` is the
main thread and gets `null` instead. It means the lineage map holds no edge for
this agent, or could not be read at all. Causes, most common first:

1. **Nothing could see the spawn.** Claude Code's own internal agents are
   started without a `PreToolUse` on the `Agent` tool that any registerable hook
   sees, so no pending spawn is ever recorded. This is the expected, permanent
   case — see [[Parent lineage without the sidecar]].
2. **The claim found no match.** At `SubagentStart` the child looks for an
   unclaimed spawn of its own `agent_type`; there is none when every matching
   spawn is already claimed, or when the `agent_type` on the start payload
   differs from the `subagent_type` the `Agent` call named (a call naming none
   is recorded as `general-purpose`).
3. **The claim was contradicted.** `fold_edges` drops a claim whose spawn a
   later tool result assigned to a different agent, so that agent reads
   unresolved rather than wrongly parented. Deliberate.
4. **The spawn was seen but not recorded.** `PreToolUse` carried no
   `tool_use_id`, or the record did not fit the 1024-byte cap, or the append
   failed.
5. **The map was not readable.** No `session_id` on the payload, the session's
   `.jsonl` pruned after two days, a half-written tail line skipped by the
   reader, or the writing and reading hooks disagreeing about the lineage root —
   `CLAUDE_HARNESS_LINEAGE_ROOT`, or the `CLAUDE_PROJECT_DIR` bug in [[TODO]].
6. **Anything raised.** Every failure in resolution is caught and answered with
   the marker, because a hook may not disrupt a session.

An ambiguous claim is *not* this case: it logs a real parent and carries the
subtitle `unconfirmed parent — ambiguous spawn claim`.

## UNKNOWN_MODEL

Written by `logger/hook/claude_hook.py` into the `model=` part of the three
subagent messages. The cause depends on which line it is.

On `Subagent Spawned`, read off the `Agent` call being watched:

1. **The call named no model.** Claude Code then answers with the agent
   definition's or the parent's, and that resolution is not in this payload.
2. **The call was a `fork`.** A fork inherits the parent's model and any `model`
   argument is ignored, so the call's value is deliberately not read.
3. `tool_input` absent or not a dict.

On `Subagent Start` and `Subagent Work Done`, read back out of the lineage map:

4. **The tool result has not landed.** `tool_response.resolvedModel` is the
   authority and arrives with `PostToolUse`; for a foreground spawn that is
   after the child has started, and the spawn record has a model only if the
   call named one. A background spawn is usually answered first.
5. **The agent has no edge in the map** — every cause under
   `UNKNOWN_PARENT_AGENT_ID` above. An agent known only from its own `detail`
   record has an effort but no model.
6. **The model was dropped to fit the byte cap.** `model` is the first field
   `lineage_store` drops when a record would exceed 1024 bytes.
7. **The tool result carried no `resolvedModel`**, or a non-dict
   `tool_response`.
8. **Anything raised** while reading the lineage, which answers with both fields
   unobserved.

## UNKNOWN_EFFORT

Same three messages. Effort comes from the child itself and from nowhere else,
so two of the three lines can never carry it:

1. **`Subagent Spawned`: always, by construction.** Only the child says what it
   ran at, and it says so on the way out. The `effort.level` sitting on the
   spawner's own payload is the *spawner's* and is never read — a `sonnet`
   parent at `xhigh` spawning a `haiku` child would otherwise log `xhigh` for a
   child running at no effort at all.
2. **`Subagent Start`: always.** `SubagentStart` carries an id and an agent type
   and nothing else, and nothing has observed the child's effort yet.
3. **`Subagent Work Done`: a fault.** By then `SubagentStop` should have
   recorded the child's own effort. The marker means that detail record never
   landed: no `agent_id` on the stop payload, a failed append, a lineage root
   mismatch, or an exception. A model that takes no effort parameter is not this
   case — it records `NO_EFFORT` and prints `effort=none`.

Both the timing and the payload evidence are
[[Model and effort come from the spawn]].

## UNKNOWN_SKILL_NAME

On a `Skill Triggered` line, written by `logger/hook/claude_hook.py` when the
`Skill` tool call carries no `skill` parameter, or its `tool_input` is absent or
not a dict. The skill's name is the whole point of that line, so the gap is
spelled out rather than left to read as an ordinary message.

## Related

- [[Hook]] — what writes these lines, and what each one carries
- [[TODO]] — open: every unknown value should print red, not just the parent one
