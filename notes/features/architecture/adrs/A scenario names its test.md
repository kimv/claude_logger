---
type: decision
description: Why every scenario ends with a `Test:` line, which suites the name is resolved against, and what becomes of a scenario with no resolvable test.
feature: architecture
status: active
audience: claude
---

# A scenario names its test

Each scenario ends with a `Test:` line naming the test function that proves it,
and that name is resolved **only against `tests/`**. A scenario with no
resolvable test becomes a suggested `[automated-test]` line — see
[[Drift is a suggestion, never an error]].

```markdown
**3 — Another subagent spawned it**
Given subagent `A` called the `Agent` tool
When a line is written for subagent `B`, which started from that call
Then `parentAgentId` is `A`'s agent id, at any depth.
Test: `G_a_subagent_spawned_another_W_a_line_is_written_T_the_parent_is_the_spawner`
```

`check` greps `tests/*_test.py` and `vault_doctor/*_test.py` for
`def <name>(`. Unresolved is a suggestion, never an error.

## Why the function name and not an id comment

The alternative was a `# ac:3` comment above each test, diffed against the
scenario numbers. Naming the function instead:

- edits no code at all — the names already exist, 240 of them, in the
  `G_<premise>_W_<action>_T_<assert>` form the project already writes;
- cannot orphan on a renumber, because it does not depend on the number;
- breaks loudly when a test is renamed, which is the point of having the link.

## Why not any suite that happens to hold the name

[[E2E over unit tests]] is the binding decision: new behaviour is covered by
[[Testing]]'s suite, not by adding a unit test file. If a scenario could point
at `logger/hook/*_test.py`, the convention would trace a suite the project has
decided to stop growing, and new work would have nowhere to point.

### `vault_doctor/` was added to the set

The paragraph above said that if e2e-only traceability turned out to be
unusable, the thing to reopen was the e2e-only choice rather than this check.
That is what happened: [[E2E over unit tests]] now carries an exception for
`vault_doctor/check_notes_integrity.py`, whose rules are predicates over a
folder of notes rather than behaviour only a session can show. So the
resolution set is `tests/` **and** `vault_doctor/` — and it grows only when
that decision grows, never on its own.

The two other unit suites, `logger/*_test.py` and `logger/hook/*_test.py`, stay
out of it. They are existing coverage the project has decided not to grow, and
pointing a scenario at one would trace work to a suite nothing new is written
in — which is the reason this section exists.

**The cost, stated rather than hidden:** `tests/` holds exactly one `def G_`
function today. Almost every scenario written under
[[Acceptance criteria get their own folder]] starts unproven, and each prints
an `[automated-test]` suggestion. That backlog is not a fault in the check — it
is the work list, and it is the honest price of e2e-only traceability. If it
turns out to be unusable, the thing to reopen is the e2e-only choice, not the
check.

## What it does not prove

That the test asserts the scenario. A `Test:` line proves a function of that
name exists in `tests/`, nothing more. Semantic coverage stays a human read.

Part of [[Architecture]].
