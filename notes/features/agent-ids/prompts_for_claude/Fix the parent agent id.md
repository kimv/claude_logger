---
type: prompt
feature: agent-ids
status: active
---
Start by writing a plan for fixing the parentAgentId bug.  Examine it in the notes. Ask me questions if there are ambiguities. You must be extra certain you understand the problem before proceeding: measure twice, cut once. I will review this plan before you proceed. 
Disregard the current implementation. I want this functionality implemented from scratch in their separate python files. The hook scripts will then use the id resolver scripts to get the correct ids. Write up a test plan that will test the correct ids on all main agents, subagents and sub-subagents against both sonnet and haiku models. Leave opus out of it for now.