---
type: todo
description: Cleanup — move the hook wiring out of the gitignored `.claude/settings.local.json` so it travels with a clone.
kind: cleanup
feature: hook
status: open
---

# Move hook config into settings.json

`.claude/settings.local.json` is currently gitignored, so the hook wiring is not
shared. Un-ignore it and move the hook config into `.claude/settings.json`.
