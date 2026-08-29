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
- [x] Trim message to 50 chars max
- [x] When logging read, greb, etc -> add size of output to message/payload
- [x] Create and document logging tag levels: debug, info, warn, error
- [x] When logging read, greb, etc -> change tag from info(I) to debug(D)
- [x] add a --level argument to the log_tail.py script to filter levels
- [x] make debug titles light blue
- [x] raise the guardrail log level to warn
- [ ] missing parent agent ids result in `atch` because it's trimmed. renamed the tag. maybe increase char limit to 6


## Cleanup
- [ ] [chore] Split up the logger — [[Split up the logger]]
