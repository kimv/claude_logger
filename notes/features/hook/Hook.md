---
type: feature
feature: hook
status: active
---

# Hook

Claude Code hooks that feed session events into the [[Logger]]. Code lives in
`logger/hook/`, wiring lives in `.claude/settings.local.json`.

## Notes
- [[Hooking into claude]] — original spec, v1 shipped

Agent-identity bugs (parentAgentId, main agent id vs session id) moved to
their own feature: [[Agent-ids]].

## Open work
- [[Log output spills into context]]
- [[Deferred v1 trigger points]]
- [[Split up the hook script]]
- [[Move hook config into settings.json]]

See [[TODO]] for everything currently open.
