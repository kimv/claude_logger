---
type: decision
description: Why every scenario ends with a `Test:` line, which suite the name is resolved against, and what becomes of a scenario with no test named yet.
feature: architecture
status: active
audience: claude
---

# A scenario names its test

Each scenario ends with a `Test:` line naming the test function that proves it,
and that name points **only into `panel/`**. A scenario with no test named yet
is suggested `[automated-test]` work, not an error.

````markdown
**3 — Another subagent spawned it**
Given subagent `A` called the `Agent` tool
When a line is written for subagent `B`, which started from that call
Then `parentAgentId` is `A`'s agent id, at any depth.
Test: `G_a_subagent_spawned_another_W_a_line_is_written_T_the_parent_is_the_spawner`
````

## Why one tree and not any suite holding the name

`panel/` is the whole of the code, and `panel/pytest.ini` fixes the shape a test
name takes — `python_files = *_test.py`, `python_functions = G_*` — so a
scenario name and a test name are written in the same words and a reader can
grep one from the other. Naming a function anywhere else would trace a scenario
to something the project does not run.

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
