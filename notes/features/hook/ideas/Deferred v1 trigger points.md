---
type: idea
kind: feature
feature: hook
status: open
---

# Deferred v1 trigger points

Marked "future version" in the v1 spec ([[Hooking into claude]]), still open.

## Trigger points
- subagent start
- subagent work done
- permission request
- permission use (even if already pre-approved)

## Extra information
- current parent agent id -> maps to `parentAgentId`

## Open questions
- Can the parent agent id still be obtained for sub-subagents?
- Can subagent start be hooked into at all?
