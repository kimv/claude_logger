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

## Decisions
- [[E2E over unit tests]] — no new unit tests get written; this suite is the
  default going forward

# TODO - first iteration
- [x] create given when then scenarios, start small -> 1 test: WHEN session is started THEN id, main agent tag, timestamp,  are recorded, etc
- [x] centralise the test files
- [x] do not touch the old tests
- [x] do not touch production code
- [x] scripts over direct ai usage -> I must be able to run from the command line
- [x] create sonnet subagents to search online how to create the command -> can i run a claude agent with specific instructions and clear context from cmd line, like `claude --model sonnet --effort low --barebones(no useless context like project files) --prompt "Hello!"`

# TODO - 2nd iteration
- [x] Add more assertions to the existing test -> test it also produced SessionEnd and MainAgentWorkDone entries

# TODO - 3rd iteration
- [x] create params to test against [haiku, sonnet-low, sonnet-medium]
- [x] run test with multiple parameters

# TODO - 4th iteration
- [x] tests must write to separate db -> what are my options for changing the db the logger writes to in tests?
# TODO - 5th iteration
- [x] make the commands use `--disable-slash-commands`, `--strict-mcp-config`

# TODO - next step
- [x] remove the pytest.mark.skipif check -> tests must fail loudly
- [x] should the tests/README.md file be that big? and should it not live under notes instead? it's likely that some of the information in there is already in notes -> no: it stays code-adjacent so a developer running the suite doesn't need the vault; trimmed the real duplication instead — this note no longer repeats the agents-table explanation or the command-line flags
- [x] update the command line section of these notes because it already uses  the --disable-slash-commands and --strict-mcp-config -> done, the example command and its flag list now match `claude_runner.build_command`
- [x] update the notes -> is anything mentioned in the notes that is already implemented or is implemented differently? -> audited against `tests/*.py`; the command line section was the one drifted spot, now fixed

# TODO - future iterations
- [ ] enforce soft fails until test is over -> then report all failures
- [ ] think what a skill might look like for tests to test a log is created when skill is invoked -> very lightweight + 100% assurance it triggers + absolute minimal context usage 
- [ ] create test for skill invocation log for main agent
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
