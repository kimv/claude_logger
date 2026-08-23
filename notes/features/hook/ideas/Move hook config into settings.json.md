---
type: idea
kind: cleanup
feature: hook
status: open
---

# Move hook config into settings.json

`.claude/settings.local.json` is currently gitignored, so the hook wiring is not
shared. Un-ignore it and move the hook config into `.claude/settings.json`.
