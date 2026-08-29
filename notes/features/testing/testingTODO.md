---
type: index
feature: testing
status: active
---

# Testing TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[manual-test]` or
`[automated-test]`. Detail lives in the linked note. See [[TODO]] for
vault-wide and cross-feature items.

## To test
- [ ] [chore] Soft fail: enforce soft fails until test is over -> then report all failures; make it an architectural decision
- [ ] [chore] add an optional -env parameter to the log_tail.py script -> default=dev(has the current value of the logs db path) and test(points to the test db)

## Features
- [ ] [manual-and-automated-test] add this as another tag
- [ ] [feat] build a runner that drives an interactive claude session (a pty), so permission prompts can be answered and `Permission Request` rows asserted for the main agent; actually, find a way to do it through CLI first
- [ ] [feat] create test for permission request logs for child agents, once that runner exists
- [ ] [feat] create test for skill invocation log for main agent; add it to the existing file testing the main agent as a new test
- [ ] [feat] create tests for children agents main fields
- [ ] [feat] create tests for child agents invoking skills
- [ ] [automated-test] test hooks get called

## Cleanup
- [ ] [chore] think what a skill might look like for tests to test a log is created when skill is invoked -> very lightweight + 100% assurance it triggers + absolute minimal context usage
- [ ] [chore] spike: can I run test subjects in sandbox
