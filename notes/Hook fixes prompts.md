# Don't spill over 
Check the hook -> check the logger -> does it return the message to the agent? if so -> make it only return when there's an error

# Main agent id is actually session id
- add session id to logs (if agentId == session id -> main agent; write the agent id as ----MAIN AGENT---)
- can I still get the parent agent id somehow for sub-subagents? 
- can I see/hook into when a subagent is started?

