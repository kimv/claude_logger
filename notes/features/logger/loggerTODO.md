---
type: index
feature: logger
status: active
---

# Logger TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[manual-test]` or
`[automated-test]`. Detail lives in the linked note. See [[TODO]] for
vault-wide and cross-feature items.

## To test
- [ ] [manual-test] Formatter: Indent child agents in logs; Indent grandchild agents twice

## Features
- [ ] [feat] Formatter: create note folder for formatter

## Cleanup
- [ ] [chore] Split up the logger — [[Split up the logger]]
- [ ] [chore] formatter update: log timestamp before the title, one the same line; log agent ids on the next line like this: `id={currentAgentId} | session={sessionId} | parent={parentAgentId}`; the tag and the message go on a new line; the indents apply to all lines
