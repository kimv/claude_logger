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

Agent-identity bugs (parentAgentId, main agent id vs session id) moved to
their own feature: [[Agent-ids]]. Both are fixed.

## Open work
- [[Hook script not found via CLAUDE_PROJECT_DIR]] — bug; the wiring
  breaks when the project dir is not the repo root
- [[Log output spills into context]] — hook stdout lands in the model's context
- [[Deferred v1 trigger points]] — events left out of v1, some since shipped
- [[Split up the hook script]] — cleanup; `claude_hook.py` does too much
- [[Move hook config into settings.json]] — share the wiring instead of
  gitignoring it

See [[TODO]] for everything currently open.
