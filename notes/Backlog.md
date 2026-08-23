---
status: active
type: backlog
---

# Bugs

## Main agent id is actually session id
- main agent id is not the agent id -> it's the session id; ensure parent id is always set correctly
- add session id to logs (if agentId == session id -> main agent; write the agent id as `----MAIN AGENT---`)

## Don't spill over
Log lines enter Claude's context. Because stdout printing is kept, the banner and message land in the model's context at every session start, ANSI codes included. They are treated as plain text, not parsed as a JSON hook response, because the first non-whitespace character is `-` rather than `{`.

Check the hook -> check the logger -> does it return the message to the agent? if so -> make it only return when there's an error

# Deferred from [[Hooking into claude]]
Marked "future version" in the v1 spec, still open.

## Trigger points
- subagent start
- subagent work done
- permission request

## Extra information
- current parent agent id -> maps to parentAgentId

# Cleanup
- Clean up logger -> split up
- Clean up hooks script -> split up into classes or something
- add settings.local.json from gitignore -> move hook into settings.json

# Ideas
- collapse the tests into patterns like `{time} | {agentId} | {etc}` instead of individual scenarios - maybe????

# Open questions
- can I still get the parent agent id somehow for sub-subagents?
- can I see/hook into when a subagent is started?

