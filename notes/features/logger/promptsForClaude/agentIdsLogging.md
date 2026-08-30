---
status: done
feature: logger
type: prompt
description: The original prompt Kim handed Claude to add agent id, parent agent id and session id to the log line, kept as a record of what was asked for, headed by the one part built differently.
---

**One thing was built differently.** `ERROR_MISSING_AGENT_ID` never shipped. A
missing agent id is a render-only marker, `MISSING_AGENT_ID` in
`log_format.py`, printed as `noAgent` — [[unknownLogValues]], [[dataTypes]]. The
`" | "` separator and the ids sitting between the time and the tag are still
exactly as asked.

All the relevant files are in the logger dir. Load logger.py and logger_test.py into context. Then update the files as such:
# logger.py
Add new parameter to the log method. Separate them with a " | " between them. Place them between the time and the tag.  
## agentId parameter
- add an agentId parameter to the log method
- the parameter must not be null -> log it as an "ERROR_MISSING_AGENT_ID" instead of the actual id
## parentAgentId parameter
- add a parentAgentId parameter to the log method
- this parameter can be null -> log it as "null" if it's missing
# logger_test.py
- update the tests 
