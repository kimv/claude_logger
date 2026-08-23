---
type: idea
kind: bug
feature: agent-ids
status: open
---

# Session id vs agent id

The main agent's id is not an agent id — it is the session id. Consequences:

- Ensure `parentAgentId` is always set correctly.
- Add the session id to the logs.
- When `agentId == sessionId`, treat it as the main agent and write the agent id
  as `----MAIN AGENT---`.

Touches [[Hook]] (extraction) and [[Logger]] (formatting) — see [[Agent ids logging]].
