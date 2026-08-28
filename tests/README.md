# tests

End to end tests. Each case starts a **real Claude Code session** and asserts on
the rows the logging hooks wrote to the real database, so **a full run starts
three sessions and spends real tokens**. They live here rather than beside the
code so `cd logger && pytest` never picks them up by accident.

```bash
cd tests && python3 -m pytest -v
```

Nothing under `logger/` or `guardrail/` is touched by these; they read that code
as a library and never write through it. Those two suites stay where they are:

```bash
cd logger    && python3 -m pytest
cd guardrail && python3 -m pytest
```

| File | Holds |
| --- | --- |
| `project_paths.py` | Repo directories, and the `sys.path` inserts that make `logger/` importable from here. |
| `claude_runner.py` | Runs one `claude -p` session and hands back its session id. |
| `log_reader.py` | The rows a run caused, waited for and filtered by session id. |
| `agents.py` | The agents a scenario runs against, and what the log should say for each. |
| `session_lifecycle_test.py` | WHEN a session runs THEN its start, its turn and its end are logged, naming the session, the main agent, a time, and what it ran as. |

## The agents

`agents.py` is the parameter table. One scenario, run once per row:

| Agent | Run as | `Session End` model | `Session End` effort | `Main Agent Work Done` effort |
| --- | --- | --- | --- | --- |
| `haiku` | `--model haiku` | `claude-haiku-4-5-20251001` | `UNKNOWN_EFFORT` | `none` |
| `sonnet-low` | `--model sonnet --effort low` | `claude-sonnet-5` | `low` | `low` |
| `sonnet-medium` | `--model sonnet --effort medium` | `claude-sonnet-5` | `medium` | `medium` |

Haiku 4.5 takes no effort parameter, which is why its two effort columns differ.
`Stop` carries an effort whenever the model has one, so an absent one there is
an answer and reads `none`; `SessionEnd` carries none for any model and falls
back to the transcript, where a haiku turn records none either, so nothing
observed it and it reads `UNKNOWN_EFFORT`. Every value in the table was read off
a real run before it was written down.

The model is matched by fragment, not by its full id, so a version bump does not
break the suite.

## Naming

`G_<given>_W_<when>_T_<then>`, matching `logger/`. `pytest.ini` sets
`python_functions = G_*`, so a function without the prefix is not collected.

## No isolation yet, on purpose

Sessions run in the repo itself, against the real
`.claude/settings.local.json`, and write to `logger/logs_output/app.db`
alongside every other session. A test separates itself by noting the last row id
before it starts and filtering what appears after by the session id the run
reported — not by a database of its own. Data separation for the test
environment is a later iteration; see `notes/features/testing/Testing.md`.

`--bare` and `--safe-mode` would give a session a clean context, but both skip
hooks, which would leave nothing to assert on.
