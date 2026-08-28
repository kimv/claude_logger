---
type: feature
feature: testing
status: active
---

# Testing

This is the only kind of test written in this project now — see
[[E2E over unit tests]] for why.

End to end tests: drive a real `claude` command, then assert on the rows the
logging hooks wrote. The code is in `tests/`, which has its own
[README](../../../tests/README.md); what each file holds, the agents table,
naming, and how each run gets a database of its own, is there rather than
here — it stays code-adjacent, not in notes, so a developer running the suite
gets the mechanics without needing the vault. This note holds the why, not the
how: it does not restate the README.

Five iterations are done. One scenario, `session_lifecycle_test.py`, proves
that a session logs its start, its finished turn and its end — naming the
session, tagging the main agent, carrying a time, and saying what it ran as. It
runs once per agent in `tests/agents.py`: haiku, sonnet at low, and sonnet at
medium. The unit suites under [[Logger]] and [[Hook]] prove the same code
against payloads this project wrote itself; only a driven session proves the
wiring.

Haiku is the case worth knowing about — it is why the test holds two agents'
effort columns apart rather than asserting one shared shape. See the
README's agents table for the exact values and why they differ.

**`log_format`'s indentation is exempt from both this suite and the unit-test
ban.** [[Logger]]'s Formatter indents a row by how many agents spawned it,
read off `parent_agent_id` — but that only ever shows up in the printed line,
and this suite asserts on DB rows via `log_reader.py`, never on `log_tail.py`'s
output, and today spawns no subagent at all. Reaching it would need new
subagent-spawning E2E infra, which is what [[TODO]]'s open "create tests for
children agents" items are for. Until then, indentation has no automated
coverage — verified by hand instead.

## Decisions
- [[E2E over unit tests]] — no new unit tests get written; this suite is the
  default going forward
- [[Soft fail until the test is over]] — a scenario collects every check and
  reports them all together, instead of stopping at the first failure

## To test
- [ ] enforce soft fails until test is over -> then report all failures; make it an architectural decision

# TODO
- [ ] add an optional -env parameter to the log_tail.py script -> default=dev(has the current value of the logs db path) and test(points to the test db) 
- [ ] think what a skill might look like for tests to test a log is created when skill is invoked -> very lightweight + 100% assurance it triggers + absolute minimal context usage 
- [ ] create test for skill invocation log for main agent; add it to the existing file testing the main agent as a new test
- [ ] create tests for children agents main fields
- [ ] create tests for child agents invoking skills
- [ ] spike: can I run test subjects in sandbox

# Test structure
## Naming

```python
def G_initial_state_W_action_happens_T_assertion():
	# given
	model = "sonnet"
	effort = "low"
	prompt = "Hello!"
	// ..
	
	expected_output = create_from_given_data()
	
	# when
	run_command("claude_sonnet_low_")
	
	# then
	output = get_latest_entries_using_log_output.py_script()
	do_assertions(expected, output)
```
## Parameters to test against
agents
## Assertions
Assertions are done via `log_reader.py`, which reads the DB directly rather
than parsing `log_tail.py`'s printed lines. Each run gets its own database: a
scenario hands `claude_runner.run()` a `tmp_path`-derived `logs_root`, which
becomes `CLAUDE_HARNESS_LOGS_ROOT` for that session only, and passes the same
root to every `log_reader.py` call so it reads back only what that run wrote.

# Running a session from the command line

The exact flags now live in one place, `tests/claude_runner.py`'s
`build_command` and module docstring, so they cannot drift from what the tests
actually run — this note used to keep its own copy and it went stale against
`build_command`. Worth remembering here rather than there: `--bare` and
`--safe-mode` look like the barebones flags to reach for, but both skip hooks,
so a session run under either logs nothing and there is nothing left to
assert on.
