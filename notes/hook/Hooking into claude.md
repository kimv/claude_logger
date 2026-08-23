---
status: done (v1 only)
component: hook
type: prompt
note: v1 shipped. The trigger points and parameters marked "future version" are still open — see [[Backlog]].
---

# Context
You will assist me in creating a Claude Code hook to extract  events/information about an ongoing session. Write the hook using python. Put all necessary scripts in the logger/hook/ path.
The final objective is to log different Claude tools and events to a file for later analysis. You will receive an overview of what the project should look like but you must only implement a portion of it in v1. It will be mentioned which features are meant for v1 and which are left for a future version.
# Steps
## Analysis 
### Local logger
Check the @logger/logger.py file. Focus on how to instantiate it and the signature of the `log` method.
### Hook capabilities research
Look online for  how to identify a variety of triggers and how to extract information from them. Use  a fleet of Sonnet subagents on Medium effort to search for the following list of trigger points and the required information from them. Only search for the ones marked as implemet in v1. 
#### Trigger points
The trigger points map to the `title` parameter in the log method. Ask me if any of these events cannot be listened to via a hook.
- session start (implement in v1)
- subagent start (future version)
- subagent work done (future version)
- permission request (future version)
- skill triggered (implement in v1)
#### Extra information
Extract these data points and map them to their respective parameter on the `log` method. Check if it's possible to get this information. Ask me what to do if something cannot be retrieved. 
- current agent id -> maps to agentId (implement in v1)
- current parent agent id ->maps to parentAgentId (future version)
## Discuss
Ask me questions to resolve all ambiguities that resulted from the research so you can come up with an implementation plan. Make sure you resolve all open questions with me before writing the plan itself. Once I approve the plan you can move onto the implementation phase.
## Implement
- Create a Claude events enum with all the trigger points.
- Extract the `current agent id` out of each event.
- Map the information to the parameters from the `log` method
- send the `message` parameter as `TODO message goes here` -> leave this for a future version 
- do not test it -> I will test it myself

