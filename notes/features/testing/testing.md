---
type: feature
description: End to end tests that drive a real `claude` command and assert on the rows the logging hooks wrote. Covers why this is the only kind of test written here, which scenarios exist, and the two things the suite cannot reach.
feature: testing
status: active
---

# Testing

This is the only kind of test written in this project now — see
[[e2eOverUnit]] for why, and for the one exception it carries: the
notes integrity check's rules are predicates over a folder of notes, so they
are unit tested in `vault_doctor/` while this suite keeps proving the wiring.

Every run happens in an isolated git worktree that is released afterwards —
[[testsInReleasedWorktree]]. Two of the scenarios below commit for
real, so the main checkout is not where they belong.

End to end tests: drive a real `claude` command, then assert on the rows the
logging hooks wrote. The code is in `tests/`, which has its own
[README](../../../tests/README.md); what each file holds, the agents table,
naming, and how each run gets a database of its own, is there rather than
here — it stays code-adjacent, not in notes, so a developer running the suite
gets the mechanics without needing the vault. This note holds the why, not the
how: it does not restate the README.

## The scenarios

Seven scenarios, thirteen cases, twelve sessions. Three scenarios run once per
agent in `tests/agents.py` — haiku, sonnet at low, and sonnet at medium — for
nine iterations; the two guardrail scenarios that drive a session run once each,
against sonnet, because that is what their criteria name, and the typed-skill
scenario once against haiku, because nothing it asserts depends on the model.
The seventh starts no session at all — it fires the hook directly.

- `session_lifecycle_test.py` holds three, all about the main thread. The first
  proves that a session logs its start, its finished turn and its end — naming
  the session, tagging the main agent, carrying a time, and saying what it ran
  as. The second proves that a skill the model picked for itself is logged —
  [[sessionPicksOwnSkill]]. The third proves the other
  road into the same row: a skill typed as `/greeting`, which never becomes a
  `Skill` tool call — [[slashCommandIsSkill]].
- `subagent_lineage_test.py` holds the fourth, which is about everyone else: a
  session that spawns down two levels, and the parent each line names —
  [[grandchildProves]].
- `notes_integrity_guard_test.py` holds the last three, which are about the
  [[guardrail]]: a session asked to commit, once with the notes integrity check
  failing and once with it passing, then the escalation — the same payload fired
  at the hook twice with nothing fixed between, which is the one case a driven
  session never reaches. The first two are the only scenarios that run a git
  command, so they are also the only ones that need `bypassPermissions` and a
  branch of their own — [[commitGuardCriteria]] has both, and what
  a driven session turned out not to do.

The unit suites under [[logger]] and [[hook]] prove the same code against
payloads this project wrote itself; only a driven session proves the wiring.

Haiku is the case worth knowing about — it is why the test holds two agents'
effort columns apart rather than asserting one shared shape. See the README's
agents table for the exact values and why they differ.

Two things the suite does not cover, both unreachable rather than unwritten:
`log_format`'s indentation and `Permission Request` — see
[[e2eBlindSpots]].

## Decisions
- [[e2eOverUnit]] — no new unit tests get written; this suite is the
  default going forward
- [[softFailUntilEnd]] — a scenario collects every check and
  reports them all together, instead of stopping at the first failure
- [[sessionPicksOwnSkill]] — how a headless run is made
  to invoke a skill by itself, and the flag that silently prevents it
- [[grandchildProves]] — why the lineage scenario goes
  two levels down, and the repeated turn-done row it uncovered
- [[e2eBlindSpots]] — the two exemptions, and why each is a
  fact about the tools rather than a gap
- [[testsInReleasedWorktree]] — every test run gets an isolated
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

The exact flags live in one place, `tests/claude_runner.py`'s `build_command`
and module docstring, so they cannot drift from what the tests actually run.
Do not copy them here. Worth remembering here rather than there: `--bare` and
`--safe-mode` look like the barebones flags to reach for, but both skip hooks,
so a session run under either logs nothing and there is nothing left to
assert on.

Capping a session's output is the other flag worth not reaching for —
[[outputTokenCap]]: there is no `--max-tokens`, the environment variable that
does exist breaks any turn that emits a tool call, and output is under one
percent of what a run spends anyway.
