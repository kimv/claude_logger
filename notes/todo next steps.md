
 - colored sections in logs - done!
 - collapse the tests into patterns like {time} | {agentId} | {etc} instead of individual scenarios - maybe????
 - add settings.local.json from gitignore -> move hook into settings.json 

# Hook 
- main agent id is not the agent id -> it's the session id; ensure parent id is always set correctly
- Reduce claude's context -> Log lines enter Claude's context. Because stdout printing is kept, the                                                           
     banner and message land in the model's context at every session start, ANSI                                                      
     codes included. They are treated as plain text, not parsed as a JSON hook                                                        
     response, because the first non-whitespace character is - rather than {.

# Clean up logger
- split up
# Clean up hooks script
- split up into classes or something
