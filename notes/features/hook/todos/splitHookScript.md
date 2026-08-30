---
type: todo
description: Cleanup — `logger/hook/claude_hook.py` does too much and should be split into modules.
kind: cleanup
feature: hook
status: open
---

# Split up the hook script

`logger/hook/claude_hook.py` does too much. Split into classes or separate modules.

The logger-side cleanup is [[loggerRefactorPlan]]. Its wave D cuts into this
file, and the message-composition split it defers is the
rest of this item — take that after its step 17, not before.
