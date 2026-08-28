---
type: feature
feature: testing
status: active
---

# Testing

End to end tests: drive a real `claude` command, then assert on the rows the
logging hooks wrote. The code is in `tests/`, which has its own
[README](../../../tests/README.md); what each file holds, and how each run
gets a database of its own, is there rather than here.

Five iterations are done. One scenario, `session_lifecycle_test.py`, proves
that a session logs its start, its finished turn and its end — naming the
session, tagging the main agent, carrying a time, and saying what it ran as. It
runs once per agent in `tests/agents.py`: haiku, sonnet at low, and sonnet at
medium. The unit suites under [[Logger]] and [[Hook]] prove the same code
against payloads this project wrote itself; only a driven session proves the
wiring.

Haiku is the case worth knowing about. It takes no effort parameter, so its
`Main Agent Work Done` row reads `none` — an answer — while its `Session End`
row reads `UNKNOWN_EFFORT` — a gap. The two must not read alike, and the test
holds them apart.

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

# To test
- [x] remove the pytest.mark.skipif check -> tests must fail loudly
- [ ] should the tests have a readme file? should it be that big? should it not live under notes? -> it already has one, `tests/README.md`, 68 lines, outside notes
- [ ] update the command line section of these notes because it already uses  the --disable-slash-commands and --strict-mcp-config -> done, the example command and its flag list now match `claude_runner.build_command`
- [ ] update the notes -> is anything mentioned in the notes that is already implemented or is implemented differently? -> audited against `tests/*.py`; the command line section was the one drifted spot, now fixed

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

Answered from `claude --help` on the installed version, which is more current
than anything a web search would return. This is the command `claude_runner.py`
actually builds, not a starting point still to be tightened.

```bash
claude -p "Hello!" --model sonnet --effort low --output-format json \
  --permission-mode acceptEdits --disable-slash-commands --strict-mcp-config
```

- `-p` / `--print` — non-interactive: run the prompt, print, exit.
- `--model` — an alias (`sonnet`, `haiku`, `opus`) or a full id.
- `--effort` — `low | medium | high | xhigh | max`.
- `--output-format json` — the result object carries `session_id`, which is what
  ties a run to the rows it caused. `logger/hook/live_lineage_check.py` already
  reads it the same way.
- `--permission-mode acceptEdits` — the driven prompts ask for no tool at all, so
  this is enough to keep a stray prompt from silently blocking the run.
- `--disable-slash-commands`, `--strict-mcp-config` — narrow the context without
  skipping hooks, unlike `--bare` below.

**`--bare` is not the barebones flag to reach for.** It does strip context, but
it also skips hooks, so a session run under it logs nothing and there is nothing
left to assert on. `--safe-mode` disables hooks too. A throwaway working
directory would narrow the context further still — see `write_settings` in
`live_lineage_check.py` for a project directory built that way — but the tests
run in the repo itself instead, deliberately: see Isolation in the
[README](../../../tests/README.md).
