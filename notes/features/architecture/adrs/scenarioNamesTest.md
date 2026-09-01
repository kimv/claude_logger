---
type: decision
description: Why every scenario ends with a `Test:` line, which suite the name is resolved against, and what becomes of a scenario with no test named yet.
feature: architecture
status: active
audience: claude
---

# A scenario names its test

A scenario that has a test names it in a `Test:` line, and that name points
**only into `panel/`**. A scenario with no test named yet is suggested
`[automated-test]` work, not an error, so most scenarios carry no such line.

````markdown
**2 — The main thread spawned it**
Given the main thread called the `Agent` tool
And the subagent it spawned has started
When any line is written for that subagent
Then `parentAgentId` is the main agent's id.
Test: `G_pending_spawn_W_handle_subagent_start_T_claim_lands_on_own_row`
````

## Why one tree and not any suite holding the name

`panel/` is the whole of the code, and `panel/pytest.ini` fixes the shape a test
name takes — `python_files = *_test.py`, `python_functions = G_*` — so a test
name is a given-when-then read in the same order as the scenario, and one name
greps straight to the other. Naming a function anywhere else would trace a
scenario to something the project does not run.

**The cost, stated rather than hidden:** a scenario written under
[[acceptanceCriteriaFolder]] starts with no `Test:` line at all. That backlog is
the work list, and it is the price of writing the scenario before the test.

## Nothing resolves the name for you

No check greps for the function, so a `Test:` line is a claim a reader verifies
rather than a fact a tool asserts — the same shape as [[suggestionNotLint]].

## What it does not prove

That the test asserts the scenario. A `Test:` line proves a function of that
name exists, nothing more. Semantic coverage stays a human read.

Part of [[architecture]].
