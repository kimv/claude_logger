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

## Open work
- [[Session id vs agent id]]
- [[Log output spills into context]]
- [[Deferred v1 trigger points]]
- [[Split up the hook script]]
- [[Move hook config into settings.json]]

See [[TODO]] for everything currently open.
