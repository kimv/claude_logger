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
- [ ] [chore] formatter update: log timestamp before the title, one the same line; log agent ids on the next line like this: `id={currentAgentId} | session={sessionId} | parent={parentAgentId}`; the tag and the message go on a new line; the indents apply to all lines

## Formatter
### Tidy up
- [ ] remove the id=, session=, parent=, model=, effort= prefixes
- [ ] shorten the error names and camelCase them: UNKNOWN_MODEL = nullModel, The claim found no match = noMatch, etc
- [ ] INFO becomes I
- [ ] change `TODO message goes here` to `noPayload`
- [ ] remove the line separator above each title
- [ ] make the text smaller; * .75
## Cleanup
- [ ] [chore] Split up the logger — [[Split up the logger]]
