---
type: feature
feature: hook
status: active
---

# Hook

Claude Code hooks that feed session events into the [[Logger]]. Code lives in
`logger/hook/`, wiring lives in `.claude/settings.local.json`.

Registered: `SessionStart`, `SessionEnd`, `SubagentStart`, `SubagentStop`, and
`PreToolUse` on the `Skill` and `Agent` tools. `PostToolUse` on `Agent` is
registered too but logs nothing — it only confirms a lineage edge.

`SessionEnd` is registered without a matcher, so it fires however the session
ended — `clear`, `resume`, `logout`, `prompt_input_exit` or `other`. The reason
is on the payload and is deliberately not logged: the line carries the
placeholder message like every other lifecycle line, and no field holds a reason
yet. Claude Code gives every `SessionEnd` hook in the settings a shared 1.5
second budget and lets none of them block, so this one may only ever write its
one row.

`Stop` is registered in the same file and is not one of these: it runs
`guardrail/guardrail_hook.py`, which guards the vault rather than logging a
session — see [[Guardrail]]. `SessionStart` runs both.

Every line still carries the placeholder message, except two. `Skill Triggered`
carries the name of the skill that was run — the `skill` parameter of the
`Skill` tool call, spelled the way it was called, so a plugin skill keeps its
`plugin:skill` prefix. A call naming no skill logs `UNKNOWN_SKILL_NAME` rather
than something that reads like an ordinary message.

`Subagent Spawned`, `Subagent Start` and `Subagent Work Done` carry
`model=<model> effort=<level>`, always about the subagent the line is *about*.
The spawn reads the model off the `Agent` call it is watching — a call naming
none, or a `fork`, which inherits the parent's, logs `UNKNOWN_MODEL`. The other
two read it back out of the lineage map, since it is not in their payloads — see
[[Model and effort come from the spawn]]. A subagent's effort is only knowable
once it has stopped, so both the spawn and the start line read `UNKNOWN_EFFORT`
and the work done line reads what it ran at. A model that takes no effort logs
`effort=none`.

Every reason each of those markers can appear — `UNKNOWN_PARENT_AGENT_ID`,
`UNKNOWN_MODEL`, `UNKNOWN_EFFORT`, `UNKNOWN_SKILL_NAME` — is catalogued in
[[Unknown log values]], along with the renderings that look like gaps but are
not. **When adding a new unknown marker, or on finding a new cause for an
existing one, write it into that note in the same change.**

Title banners are coloured by event: `Session Start` green, `Subagent Start` a
darker green under it, `Subagent Work Done` grey and `Session End` black, so a
log scrolls as openings first, depth reads off the shade, and the two ends of a
session are the two ends of the scale. `Skill Triggered` and `Subagent Spawned`
stay uncoloured — they punctuate a session rather than bound it. Both the
palette and the map of event to colour live in `logger/log_format.py`, as
`TITLE_COLORS` — the table stores no formatting, so nothing about a colour is
decided here.

**When adding a new `ClaudeEvent`**, always ask Kim whether they want a
specific colour for its title banner, and suggest one — do not silently pick a
colour or leave it uncoloured by default. Base the suggestion on what the event
means: an opening event reads as a shade of green, work finishing as grey, a
problem worth finding as red, and an event that only punctuates a session
(rather than bounding one) as uncoloured, matching the scheme above.

The hook writes to the log file and prints nothing. Claude Code reads a hook's
stdout back into the model's context, so a printed log line costs tokens at
every session start — see [[Log output spills into context]], fixed. Only a
failure is printed. `Logger` still echoes by default for anyone running it by
hand; the hook passes `echo=False`.

Agent-identity bugs (parentAgentId, main agent id vs session id) moved to
their own feature: [[Agent-ids]]. Both are fixed.

## Decisions
- [[Model and effort come from the spawn]] — why the `Subagent Start` line
  reads its model and effort out of the lineage map rather than its own payload

## Open work
- [[Hook script not found via CLAUDE_PROJECT_DIR]] — bug; the wiring
  breaks when the project dir is not the repo root
- [[Deferred v1 trigger points]] — events left out of v1, some since shipped
- [[Split up the hook script]] — cleanup; `claude_hook.py` does too much
- [[Move hook config into settings.json]] — share the wiring instead of
  gitignoring it

See [[TODO]] for everything currently open.
