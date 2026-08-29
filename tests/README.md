# tests

End to end tests. Each case starts a **real Claude Code session** and asserts on
the rows the logging hooks wrote to the real database, so **a full run starts
six sessions and spends real tokens**. They live here rather than beside the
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
| `session_lifecycle_test.py` | Two main-thread scenarios: WHEN a session runs THEN its start, its turn and its end are logged, naming the session, the main agent, a time, and what it ran as; and WHEN the session is greeted THEN the skill it reached for on its own is logged. |

## The skill-trigger scenario

The second scenario sends one word — `hello` — and asserts a `Skill Triggered`
row naming `greeting`. The prompt never says "skill" and is not a slash
command, so the row can only come from the model reading
`.claude/skills/greeting/SKILL.md`'s description and choosing to load it. That
is the point: it tests **automatic** invocation, which is the part a slash
command would not exercise.

`greeting` exists for this test and does nothing else — a description, and a
body saying to reply `hello` and stop. It is deliberately the smallest skill
that can be picked: one short description is what every session in this repo
pays for it in context.

Two things had to be true for it to work, and both were established by running
sessions rather than by reading docs:

- **`--disable-slash-commands` removes the `Skill` tool**, not just slash
  commands. A session run with it can name the skills it can see and has no way
  to invoke one — asked outright to use the `Skill` tool, it searches, finds no
  such tool and says so. So `claude_runner.run()` takes `skills_enabled`, off
  by default, and this scenario is the only caller that turns it on.
- **A greeting alone is enough to trigger it.** All three agents picked the
  skill from `hello`. Reliability comes from the description telling the model
  not to answer from memory, the same shape `math` uses.

## The agents

`agents.py` is the parameter table. Each scenario runs once per row:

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

## Isolation

Sessions run in the repo itself, against the real
`.claude/settings.local.json`, so the hooks under test are the ones a normal
session fires. But each test hands `claude_runner.run()` a `tmp_path`-derived
`logs_root` (and `lineage_root`), which becomes `CLAUDE_HARNESS_LOGS_ROOT` /
`CLAUDE_HARNESS_LINEAGE_ROOT` for that subprocess only, so the run writes to a
database of its own rather than to `logger/logs_output/app.db`.
`log_reader.py` takes the same `logs_root` on every call, so a scenario reads
back only what its own run wrote — not a second test running beside it, and not
Kim's own session. Passing no `logs_root` at all still falls back to the repo's
real database, which is what a manual `claude -p` run does.

`--bare` and `--safe-mode` would give a session a clean context, but both skip
hooks, which would leave nothing to assert on. `--disable-slash-commands` and
`--strict-mcp-config` are the two that do strip context without touching hooks;
the first is what `skills_enabled` turns off, for the one scenario that needs a
skill to be reachable.
