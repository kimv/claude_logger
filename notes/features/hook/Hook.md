---
type: feature
feature: hook
status: active
---

# Hook

Claude Code hooks that feed session events into the [[Logger]]. Code lives in
`logger/hook/`, wiring lives in `.claude/settings.local.json`.

Registered: `SessionStart`, `SubagentStart`, `SubagentStop`, and `PreToolUse`
on the `Skill` and `Agent` tools. `PostToolUse` on `Agent` is registered too but
logs nothing — it only confirms a lineage edge.

Every line still carries the placeholder message, except two. `Skill Triggered`
carries the name of the skill that was run — the `skill` parameter of the
`Skill` tool call, spelled the way it was called, so a plugin skill keeps its
`plugin:skill` prefix. A call naming no skill logs `UNKNOWN_SKILL_NAME` rather
than something that reads like an ordinary message.

`Subagent Start` and `Subagent Work Done` carry `model=<model> effort=<level>`.
Neither is in their payloads, so both are read back out of the lineage map — see
[[Model and effort come from the spawn]]. A subagent's effort is only knowable
once it has stopped, so the start line reads `UNKNOWN_EFFORT` and the work done
line reads what it ran at. A model that takes no effort logs `effort=none`.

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
