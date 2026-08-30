---
type: index
description: Open work on the end to end test suite — new scenarios, the interactive runner needed before permission prompts can be asserted, and test-tooling chores.
feature: testing
status: active
---

# Testing TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[manual-test]`
`[automated-test]` or `[manual-and-automated-test]`. Detail lives in the linked
note. See [[TODO]] for vault-wide and cross-feature items.

## Bugs
Answers live in: [[Testing]] · `tests/README.md`
- [ ] [bug] there's a failing test — seen again on 2.1.251: the lineage scenario's `[haiku]` case builds a chain of 1, not 2. Haiku spawns the child and the child replies instead of spawning the grandchild, so the hard assert on `CHAIN_DEPTH` fails before any soft check runs. `[sonnet-low]` passes. It is the prompt's hold on a weaker model, not the lineage — [[A grandchild proves what a child cannot]]
## To test
Answers live in: [[Testing]] · [[Soft fail until the test is over]] · [[Driving a session that picks its own skill]] · [[Log levels]] · [[Notes standards]]
- [ ] [manual-test] `manual-and-automated-test` is a documented tag — [[Notes standards]] lists it and the integrity check accepts it
- [ ] [chore] Soft fail: enforce soft fails until test is over -> then report all failures; make it an architectural decision
- [ ] [chore] add an optional -env parameter to the log_tail.py script -> default=dev(has the current value of the logs db path) and test(points to the test db)
- [ ] [feat] create test for skill invocation log for main agent; add it to the existing file testing the main agent as a new test
- [ ] [chore] think what a skill might look like for tests to test a log is created when skill is invoked -> very lightweight + 100% assurance it triggers + absolute minimal context usage
- [ ] [automated-test] grandchildren agents: a session spawns A, A spawns B, and every line names the agent that spawned it

## Features
Answers live in: [[Testing]] · [[What the e2e suite cannot reach]] · [[A grandchild proves what a child cannot]] · [[What each event's message carries]]
- [ ] [feat] e2e for concurrent spawns at different depths: main spawns A and C while A spawns B, all in flight together
- [ ] [feat] assert `log_tail.py`'s indentation on a depth-2 row, the last thing keeping the Formatter uncovered
- [ ] [feat] build a runner that drives an interactive claude session (a pty), so permission prompts can be answered and `Permission Request` rows asserted for the main agent; actually, find a way to do it through CLI first
- [ ] [feat] create test for permission request logs for child agents, once that runner exists
- [ ] [feat] assert `agent_name` on a subagent spawned *with* a name, once a runner can drive a session whose `Agent` tool has the `name` parameter — a headless one does not — [[What the e2e suite cannot reach]]
- [ ] [feat] create tests for children agents main fields
- [ ] [feat] create tests for child agents invoking skills
- [ ] [automated-test] test hooks get called

## Cleanup
Answers live in: [[Testing]] · `tests/README.md`
- [ ] [chore] spike: can I run test subjects in sandbox
