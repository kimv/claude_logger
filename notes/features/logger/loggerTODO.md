---
type: index
feature: logger
status: active
---

# Logger TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[manual-test]` or
`[automated-test]`. Detail lives in the linked note. See [[TODO]] for
vault-wide and cross-feature items.

## Bugs
- [ ] [bug] Skills are not logged if they are manually invoked by the user with the `/` command
- [ ] [bug] Skills invoked by the skill loader hook should be logged

## To test
- [ ] [bug] missing parent agent ids result in `atch` because it's trimmed. renamed the tag. maybe increase char limit to 6
- [ ] [automated-test] Log permission requests for agents -> whenever a permission is requested, a hook must be used for that; only write tests for main agent, add a todo in tests to test subagents;
- [ ] [manual-test] Be more specific with unknown values in logs -> instead of UNKNOWN_PARENT_AGENT_ID use `The claim found no match`, `The claim was contradicted`, etc

## Features
- [ ] [feat] Log permission used (even if not requested, ex: when already approved)
- [ ] [feat] Log permission denied
- [ ] [feat] Log file reads -> separate table, link to agent id
- [ ] [feat] Ability to check logs by specific sessionId

## Cleanup
- [ ] [chore] Split up the logger — [[Split up the logger]]
