---
type: feature
feature: logger
status: active
---

# Logger

Python logging for the harness. Writes timestamped, pipe-delimited lines to a
daily log file. Code lives in `logger/`.

## Notes
- [[Python logger]] — original spec
- [[Agent ids logging]] — agentId / parentAgentId columns; the bug in what
  gets passed into `parentAgentId` is tracked under [[Agent-ids]]

## Open work
- [[Split up the logger]] — cleanup; `logger.py` does too much
- [[Collapse tests into patterns]] — uncertain, may not be worth doing

See [[TODO]] for everything currently open.
