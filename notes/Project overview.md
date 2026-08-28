---
type: guide
audience: claude
status: active
---

# Project overview

Orientation for this repo: what it is, where the code lives, how to run and
test it. Read this first, then [[TODO]] for what is open. Vault conventions are
in [[Notes standards]]; the human-facing map is [[Vault guide]].

## What it does

A logging harness for Claude Code. Claude Code fires [[Hook]] scripts on
session and subagent events; each one writes a single line through the
[[Logger]] to a daily log file, so a session and the subagents under it can be
read back afterwards. Every line carries three ids — session, agent, parent
agent — which is what [[Agent-ids]] is about.

Log lines look like:

```
<time> | <session id> | <agent id> | <parent agent id>: <tag> -> <message>
```

`Logger.log` prints as well as writing, and Claude Code feeds a `SessionStart`
hook's stdout back into the model's context, so these lines also land in the
session. That is deliberate — but see [[Log output spills into context]].

## Where things are

A lookup table, not a reading list — find the one file the task needs and open
that one.

| Path | Holds |
| --- | --- |
| `logger/logger.py` | `Logger` and `LogsConfig` — line format, colours, file writing. |
| `logger/time_utils.py` | Date and time formats (`ddMMMYY-hh:mm:ss:ms`). |
| `logger/logs.config` | Log file name, log and lineage roots, default tag. |
| `logger/logs_manual_tester.py` | Logs a line every 2 seconds; run it to see output by hand. |
| `logger/hook/claude_hook.py` | The single entry point every registered hook runs. |
| `logger/hook/claude_events.py` | `ClaudeEvent` — the events that get logged, their log titles and the colour each title takes. |
| `logger/hook/agent_ids.py` | The agent and parent agent ids, and which event reveals which lineage edge. |
| `logger/hook/lineage_store.py` | The append-only lineage records, one file per session. |
| `logger/hook/live_lineage_check.py` | Drives real headless sessions to check the parents they log. Costs tokens; run by hand. |
| `guardrail/guardrail_hook.py` | The [[Guardrail]] hooks: snapshot the vault at session start, refuse a stop that lost something. |
| `guardrail/vault_state.py` | What a vault state is — TODO item texts and note paths — and what went missing between two of them. |
| `logger/*_test.py`, `logger/hook/*_test.py`, `guardrail/*_test.py` | Tests, next to the code they cover. |
| `.claude/settings.local.json` | Which Claude Code hooks call `claude_hook.py`. |
| `.claude/skills/` | Skills. `notes/SKILL.md` and `notes/vault.py` drive this vault. |
| `notes/` | This vault. The product owner: [[Notes standards]]. |

Written output is gitignored: `logger/logs_output/app_<ddMMMYY>.log` for real
runs, `logger/test_logs/` for tests, and `logger/lineage/<session id>.jsonl` for
the records behind the parent agent id — see [[Agent-ids]]. Both roots can be
pointed elsewhere with `CLAUDE_HARNESS_LOGS_ROOT` and
`CLAUDE_HARNESS_LINEAGE_ROOT`, which is how the live check isolates itself.

## Run it

The hook runs itself — it is already wired into `.claude/settings.local.json`
for `SessionStart`, `SubagentStart`, `SubagentStop`, `PreToolUse` on the `Skill`
and `Agent` tools and `PostToolUse` on `Agent`, and its banner appears at the
top of every session. The [[Guardrail]] rides on the same file, on
`SessionStart` and `Stop`. To exercise the logger directly instead:

```bash
cd logger && python3 logs_manual_tester.py        # Ctrl+C to stop
```

To replay a hook without a real event, pipe a payload into it:

```bash
cd logger && echo '{"hook_event_name":"SessionStart","session_id":"s1"}' \
  | python3 hook/claude_hook.py
```

Nothing in the hook may disrupt a session, so every failure is caught, printed
on one line, and exited from with status 0 — a silent hook means an exception
was swallowed, not that nothing fired.

## Test it

```bash
cd logger    && python3 -m pytest     # 104 tests, logger and hook
cd guardrail && python3 -m pytest     # 32 tests, the vault guardrail
```

The wiring itself only a real session can prove, so there is a second, manual
check that starts headless sessions and reads back the parents they logged:

```bash
python3 logger/hook/live_lineage_check.py --model sonnet --model haiku
```

`guardrail/` is a separate rootdir with its own `pytest.ini`, hence the two
runs. `logger/pytest.ini` is the other, so run from `logger/`: it sets
`python_files = *_test.py` and `python_functions = G_*`, and lets the hook
tests import `logger` and `claude_hook` as top level modules. Test names are
`G_<premise>_W_<action>_T_<assert>`. Tests write real files under
`logger/test_logs/` and assert on what is read back, rather than mocking the
filesystem.

## Open work

[[TODO]] is the list. The features it links into are [[Logger]], [[Hook]],
[[Agent-ids]], [[Skills]] and [[Guardrail]].
