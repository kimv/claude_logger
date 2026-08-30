---
type: feature
description: End to end tests that drive a real `claude` command and assert on the rows the logging hooks wrote. Covers why this is the only kind of test written here, which scenarios exist, and the two things the suite cannot reach.
feature: testing
status: active
---

# Testing

This is the only kind of test written in this project now — see
[[E2E over unit tests]] for why, and for the one exception it carries: the
notes integrity check's rules are predicates over a folder of notes, so they
are unit tested in `vault_doctor/` while this suite keeps proving the wiring.

Every run happens in an isolated git worktree that is released afterwards —
[[Tests run in a released worktree]]. Two of the scenarios below commit for
real, so the main checkout is not where they belong.

End to end tests: drive a real `claude` command, then assert on the rows the
logging hooks wrote. The code is in `tests/`, which has its own
[README](../../../tests/README.md); what each file holds, the agents table,
naming, and how each run gets a database of its own, is there rather than
here — it stays code-adjacent, not in notes, so a developer running the suite
gets the mechanics without needing the vault. This note holds the why, not the
how: it does not restate the README.

## The scenarios

Six scenarios. Three run once per agent in `tests/agents.py` — haiku, sonnet at
low, and sonnet at medium — for nine iterations; the two guardrail scenarios run
once each, against sonnet, because that is what their criteria name, and the
typed-skill scenario once against haiku, because nothing it asserts depends on
the model.

- `session_lifecycle_test.py` holds three, all about the main thread. The first
  proves that a session logs its start, its finished turn and its end — naming
  the session, tagging the main agent, carrying a time, and saying what it ran
  as. The second proves that a skill the model picked for itself is logged —
  [[Driving a session that picks its own skill]]. The third proves the other
  road into the same row: a skill typed as `/greeting`, which never becomes a
  `Skill` tool call — [[A slash command is a skill only if one is on disk]].
- `subagent_lineage_test.py` holds the third, which is about everyone else: a
  session that spawns down two levels, and the parent each line names —
  [[A grandchild proves what a child cannot]].
- `notes_integrity_guard_test.py` holds the last two, which are about the
  [[Guardrail]]: a session asked to commit, once with the notes integrity check
  failing and once with it passing. They are the only scenarios that run a git
  command, so they are also the only ones that need `bypassPermissions` and a
  branch of their own — [[Commit guard acceptance criteria]] has both, and what
  a driven session turned out not to do.

The unit suites under [[Logger]] and [[Hook]] prove the same code against
payloads this project wrote itself; only a driven session proves the wiring.

Haiku is the case worth knowing about — it is why the test holds two agents'
effort columns apart rather than asserting one shared shape. See the README's
agents table for the exact values and why they differ.

Two things the suite does not cover, both unreachable rather than unwritten:
`log_format`'s indentation and `Permission Request` — see
[[What the e2e suite cannot reach]].

## Decisions
- [[E2E over unit tests]] — no new unit tests get written; this suite is the
  default going forward
- [[Soft fail until the test is over]] — a scenario collects every check and
  reports them all together, instead of stopping at the first failure
- [[Driving a session that picks its own skill]] — how a headless run is made
  to invoke a skill by itself, and the flag that silently prevents it
- [[A grandchild proves what a child cannot]] — why the lineage scenario goes
  two levels down, and the repeated turn-done row it uncovered
- [[What the e2e suite cannot reach]] — the two exemptions, and why each is a
  fact about the tools rather than a gap
- [[Tests run in a released worktree]] — every test run gets an isolated
  worktree, released when the run ends, because two scenarios commit for real

## Open work
See [[testingTODO]].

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
