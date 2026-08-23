---
type: idea
kind: bug
feature: hook
status: open
---

# Log output spills into context

Log lines enter Claude's context. Because stdout printing is kept, the banner and
message land in the model's context at every session start, ANSI codes included.
They are treated as plain text, not parsed as a JSON hook response, because the
first non-whitespace character is `-` rather than `{`.

Fix direction: check [[Hook]], then [[Logger]] — does the hook return the message
to the agent? If so, only return on error.
