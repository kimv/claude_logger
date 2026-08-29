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

Nine iterations are done, across three scenarios.
`session_lifecycle_test.py` holds two of them, both about the main thread. The
first proves that a session logs its start, its finished turn and its end —
naming the session, tagging the main agent, carrying a time, and saying what it
ran as. The second proves that a skill the model picked for itself is logged;
see below. `subagent_lineage_test.py` holds the third, which is about everyone
else: a session that spawns down two levels, and the parent each line names.
All three run once per agent in `tests/agents.py`: haiku, sonnet at low, and
sonnet at medium. The unit suites under [[Logger]] and [[Hook]] prove the same
code against payloads this project wrote itself; only a driven session proves
the wiring.

Haiku is the case worth knowing about — it is why the test holds two agents'
effort columns apart rather than asserting one shared shape. See the
README's agents table for the exact values and why they differ.

**`log_format`'s indentation is exempt from both this suite and the unit-test
ban.** [[Logger]]'s Formatter indents a row by how many agents spawned it,
read off `parent_agent_id` — but that only ever shows up in the printed line,
and this suite asserts on DB rows via `log_reader.py`, never on `log_tail.py`'s
output. That is now the only thing keeping it uncovered: the suite does spawn
subagents, so a depth-2 row exists to be indented and the missing piece is an
assertion on rendered output rather than the sessions to produce it. Until
then, indentation has no automated coverage — verified by hand instead.

## A driven session can be made to pick a skill by itself

The open question was whether automatic skill invocation — the model choosing a
skill off its description, with nothing in the prompt naming it — is reachable
from a headless `claude -p` run at all, and therefore testable. It is. One word,
`hello`, makes all three agents load `greeting`, and the `Skill Triggered` row
lands.

What stood in the way was not the model but a flag: **`--disable-slash-commands`
takes the `Skill` tool away entirely**, which its name does not suggest. A
session run with it can still name the skills it can see, and has no way to
invoke one — told outright to use the `Skill` tool it searches, finds nothing,
and says the tool does not exist in its environment. Before that was understood,
the same prompt read `SKILL.md` with the `Read` tool instead, which logged a
`File Read` line and no skill line. `claude_runner.run()` now takes
`skills_enabled`, off by default so the stripped-down context Kim asked for
stays the norm, and on for this one scenario.

`greeting` is the skill written for it, and it exists for no other reason: a
description saying to load it on a greeting rather than answer from memory, and
a body saying to reply `hello` and stop. Keeping it that small is the point —
every session in this repo carries its description, so the test's standing cost
is one line of context. The "rather than from memory" wording is what makes it
reliable; a plain description of a greeting skill was not enough, and the model
simply greeted back. `math` under [[Skills]] uses the same shape. The mechanics
are in the tests README rather than here.

## A grandchild proves what a child cannot

The spawning scenario goes two levels down — main spawns `A`, `A` spawns `B` —
rather than one, and the extra level is the whole reason it exists. A child of
the main thread only proves a parent can be resolved *at all*: its answer is
`---MAIN AGENT---`, a constant from [[Marking the main agent]] that the code
could return without consulting the lineage map. A grandchild is the first case
where the answer has to be a real agent id, so it is the first that could fail
quietly. It is the automated proof of scenario 3 in
[[Parent agent id acceptance criteria]], and of scenario 5 alongside it, since
every row of an agent is checked rather than only its first.

It also rests on one assumption nothing else here tests: that a subagent's own
`Agent` call fires `PreToolUse` the same way the main thread's does. Without
that there is no edge to record and `B` would resolve to a marker. See
[[Parent lineage without the sidecar]] for what the map does with the edge once
it has it.

**A spawning session reports the main thread's turn done more than once**, and
that was found by writing this test rather than known beforehand. `Main Agent
Work Done` landed fourth in the first sonnet run — between the child's
`Subagent Start` and the child's own spawn, while the chain was still being
built — and again at the end of the run. The lifecycle scenario already counted
it as "one or more", but nothing had ever produced a second. Anything reasoning
about when a session finished has to take the last one, not the first, and the
suite now waits on `Session End` instead.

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
see [[testingTODO]].

## Decisions
- [[E2E over unit tests]] — no new unit tests get written; this suite is the
  default going forward
- [[Soft fail until the test is over]] — a scenario collects every check and
  reports them all together, instead of stopping at the first failure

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
