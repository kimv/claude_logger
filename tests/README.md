# tests

End to end tests. Each one starts a **real Claude Code session** and asserts on
the rows the logging hooks wrote to the real database, so **each run spends real
tokens**. They live here rather than beside the code so `cd logger && pytest`
never picks them up by accident.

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
| `session_start_test.py` | WHEN a session is started THEN the session id, the main agent tag and a timestamp are recorded. |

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
