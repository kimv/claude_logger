---
type: decision
description: Why the main thread is logged with the literal agent id `---MAIN AGENT---` rather than a real id.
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

Done. `resolve_agent_id` moved to `logger/hook/agent_ids.py` with the rest of
the id resolution and writes the label as `MAIN_AGENT_ID`. A `null` parent in
the lineage map reads back as the same label, which is what scenarios 2, 6 and 7
of [[Parent agent id acceptance criteria]] ask a depth-1 parent to say.
