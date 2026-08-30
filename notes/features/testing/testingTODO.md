---
type: index
description: Open work on the end to end test suite — new scenarios, the interactive runner needed before permission prompts can be asserted, and test-tooling chores.
feature: testing
status: active
---

# Testing TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[spike]` `[manual-test]`
`[automated-test]` or `[manual-and-automated-test]`. Detail lives in the linked
note. See [[TODO]] for vault-wide and cross-feature items.

# Low hanging fruit
- [ ] [feat] make test agents run with --max-tokens; can I set it to 1? do not use a worktree for this because you won't be able to run the tests
## Bugs
Answers live in: [[testing]] · `tests/README.md`
- [ ] [bug] there's a failing test — seen again on 2.1.251: the lineage scenario's `[haiku]` case builds a chain of 1, not 2. Haiku spawns the child and the child replies instead of spawning the grandchild, so the hard assert on `CHAIN_DEPTH` fails before any soft check runs. `[sonnet-low]` passes. It is the prompt's hold on a weaker model, not the lineage — [[grandchildProves]]
## To test
Answers live in: [[testing]] · [[softFailUntilEnd]] · [[sessionPicksOwnSkill]] · [[logLevels]] · [[notesStandards]]

## Features
Answers live in: [[testing]] · [[e2eBlindSpots]] · [[grandchildProves]] · [[eventMessageContents]]
- [ ] [feat] e2e for concurrent spawns at different depths: main spawns A and C while A spawns B, all in flight together
- [ ] [feat] assert `log_tail.py`'s indentation on a depth-2 row, the last thing keeping the Formatter uncovered
- [ ] [feat] build a runner that drives an interactive claude session (a pty), so permission prompts can be answered and `Permission Request` rows asserted for the main agent; actually, find a way to do it through CLI first
- [ ] [feat] create test for permission request logs for child agents, once that runner exists
- [ ] [feat] assert `agent_name` on a subagent spawned *with* a name, once a runner can drive a session whose `Agent` tool has the `name` parameter — a headless one does not — [[e2eBlindSpots]]
- [ ] [feat] create tests for children agents main fields
- [ ] [feat] create tests for child agents invoking skills
- [ ] [automated-test] test hooks get called
- [ ] [feat] only create worktree to run tests if not already in a worktree -> docs currently say to always create a worktree which prevents them from running if its already inside one

## Cleanup
Answers live in: [[testing]] · `tests/README.md`
- [ ] [spike] can I run test subjects in sandbox
