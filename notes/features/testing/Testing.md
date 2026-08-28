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

## `Permission Request` is exempt, because a driven session cannot reach it

Two exemptions now, for opposite reasons. Indentation above is unreachable
because of what this suite reads — rows, not printed lines. This one is
unreachable because of what a driven session *is*.

`PermissionRequest` is registered and logs a row like every other event — see
[[Hook]] — but this suite cannot cover it, and the exemption is a fact about
Claude Code rather than a gap in the suite.

The hook fires immediately before a permission **prompt** is shown, which only
an interactive session does. Six driven sessions on 2.1.251 were spent
establishing this, and none reached the hook: `--permission-mode default` and
`dontAsk` deny before consulting it, `auto` lets the classifier decide so
nothing is ever asked, and stream-json without an SDK `canUseTool` host
auto-denies the same way. Claude Code's own wording for the bail is "Permission
prompts are not available in this context". A control run proved the
registration itself works, so the negatives are real, not a misconfiguration.
`--permission-prompt-tool` would give a headless session an answerer, but it is
SDK-only and not a flag on this CLI.

So it is verified by hand instead: run `python3 logger/log_tail.py`, trigger a
permission prompt in an interactive session, and watch the orange banner
arrive. Closing that gap needs a runner that can drive an interactive session —
the first `# TODO` item below.

## Decisions
- [[E2E over unit tests]] — no new unit tests get written; this suite is the
  default going forward
- [[Soft fail until the test is over]] — a scenario collects every check and
  reports them all together, instead of stopping at the first failure

## To test
- [ ] enforce soft fails until test is over -> then report all failures; make it an architectural decision

# TODO
- [ ] build a runner that drives an interactive claude session (a pty), so permission prompts can be answered and `Permission Request` rows asserted for the main agent; actually, find a way to do it through CLI first
- [ ] create test for permission request logs for child agents, once that runner exists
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
