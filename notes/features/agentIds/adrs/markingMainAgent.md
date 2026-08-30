---
type: decision
description: Why the main thread is logged with the literal agent id `---MAIN AGENT---` rather than a real id.
feature: agentIds
status: active
---

# Marking the main agent

The main thread is logged with the agent id `---MAIN AGENT---`, three dashes
each side.

Claude Code sends `agent_id` in a hook payload only from inside a subagent, so
its **absence** is what identifies the main thread. 
