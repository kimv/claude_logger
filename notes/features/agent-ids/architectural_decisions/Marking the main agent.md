---
type: decision
feature: agent-ids
status: active
---

# Marking the main agent

The main thread is logged with the agent id `---MAIN AGENT---`, three dashes
each side.

Claude Code sends `agent_id` in a hook payload only from inside a subagent, so
its **absence** is what identifies the main thread. [[Session id vs agent id]]
first specified the test as `agentId == sessionId`. That described the original
implementation, which filled the agent id column with the session id for want of
anything better; the session id has its own column now, nothing writes it into
the agent id field, and the equality test would never fire. Absence replaces it.

That note also wrote the label with four leading dashes. Kim confirmed the
asymmetry was a typo, not a format.

`resolve_agent_id` in `logger/hook/claude_hook.py` already detects the main
thread this way but writes `main`. The label is the part still to change.
