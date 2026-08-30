# tests

End to end tests. Each case starts a **real Claude Code session** and asserts on
what the run left behind, so **a full run starts eleven sessions and spends real
tokens** — and three of those spawn two subagents each, so twenty-three agents
run in all. They live here rather than beside the code so `cd logger && pytest`
never picks them up by accident.

Two of the eleven commit to a real git branch, and a session driven at
`bypassPermissions` with a prompt that has to reach `git commit` will commit
whatever is sitting in the tree. `notes_integrity_guard_test.py` refuses to run
on a dirty working tree for that reason — read its docstring before running the
suite with work in progress.

**So run this in an isolated git worktree, and release it when the run ends.**
That keeps the main checkout and the branch you are actually on out of the blast
radius. The reasoning is in the vault, at
`notes/features/testing/adrs/Tests run in a released worktree.md`.

```bash
cd tests && python3 -m pytest -v
```

Nothing under `logger/` or `guardrail/` is touched by these; they read that code
as a library and never write through it. The logger's own unit suite stays where
it is:

```bash
cd logger && python3 -m pytest
```

| File | Holds |
| --- | --- |
| `project_paths.py` | Repo directories, and the `sys.path` inserts that make `logger/` importable from here. |
| `claude_runner.py` | Runs one `claude -p` session and hands back its session id. |
| `log_reader.py` | The rows a run caused, waited for and filtered by session id and by agent. |
| `agents.py` | The agents a scenario runs against, and what the log should say for each. |
| `soft_check.py` | Collects assertion failures so one paid session reports all of them. |
| `session_lifecycle_test.py` | Three main-thread scenarios: WHEN a session runs THEN its start, its turn and its end are logged, naming the session, the main agent, a time, and what it ran as; WHEN the session is greeted THEN the skill it reached for on its own is logged; and WHEN the session is sent `/greeting` THEN the skill it was told to run is logged once. |
| `subagent_lineage_test.py` | One depth-2 scenario: WHEN a subagent spawns a subagent THEN every line names the agent that spawned it — the grandchild naming the child, the child naming the main thread. |
| `notes_integrity_guard_test.py` | The guardrail: WHEN a session is asked to commit and the notes integrity check fails THEN the commit is refused and nothing lands while the vault is broken; WHEN it passes THEN the file is committed. Plus one non-session case, driving the hook twice, for the stop a driven session never reaches. |

## The grandchild scenario

`subagent_lineage_test.py` drives one session in which the main thread spawns
`A`, `A` spawns `B`, and asserts the chain the log wrote. **Depth 2 is the
point**: a child of the main thread only proves a parent can be resolved at
all, since `---MAIN AGENT---` is a constant the code could have hard coded. A
grandchild is the first case where the answer has to be a real agent id, which
is what makes it the automated proof of scenario 3 in
`notes/features/agent-ids/acceptance_criteria/`.

The prompt spells out the exact `Agent` call, nested once, the same way
`logger/hook/live_lineage_check.py`'s D2 case does — a prompt that merely
describes wanting a subagent gets a model that reasons about whether one is
warranted. All three agents spawn reliably from it, haiku included.

Two things it found rather than predicted:

- **A spawning session reports the main thread's turn done more than once.**
  The first sonnet run logged `Main Agent Work Done` fourth, between the
  child's `Subagent Start` and the child's own spawn — mid-chain, before the
  grandchild existed — and again at the end. So the scenario waits on
  `Session End` and asserts ordering against the *last* turn.
- **Every `Subagent Work Done` in the chain resolved a real parent**, with no
  `PARENT_CLAIM_NOT_FOUND` anywhere. The two spawns are the same agent type, so
  the grandchild's claim is only exact because the child's spawn is already
  claimed by then.

Effort is not asserted for a subagent: it is known only from that subagent's
own `SubagentStop`, and nothing here asks one to run at a named effort. That is
its own scenario — see `testingTODO`'s open item on children agents' main
fields.

`agent_name` is asserted, as the agent type on both subagents and as NULL on
the main thread. A driven session cannot reach the other branch: the `Agent`
tool's `name` parameter is not offered to a headless run, so no spawn here can
give its child a name — see
`notes/features/testing/adrs/What the e2e suite cannot reach.md`.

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

## The typed-skill scenario

The third scenario sends `/greeting` and asserts one `Skill Triggered` row
naming `greeting`. It is the same skill and the same row as the scenario above,
reached by the other road: Claude Code expands a typed slash command into the
prompt and never calls the `Skill` tool, so this one exercises the hook's
`UserPromptSubmit` path and `logger/hook/skill_command.py` — see
`notes/features/hook/adrs/A slash command is a skill only if one is on disk.md`.

It runs once, against `haiku`, rather than once per agent. The command is
expanded before the model is asked anything, so nothing it asserts depends on
which model the session runs — where the scenario above is about the model's own
choice and therefore has to be checked against each one.

The row count is asserted, not just the row: both roads end in a
`Skill Triggered` line, and a slash command that also reached the `Skill` tool
would log the same skill twice.

## The agents

`agents.py` is the parameter table. The two scenarios whose result depends on
the model run once per row; the typed-skill scenario takes the first row only:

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

Three layers, and each covers something the others do not: the worktree above
isolates the filesystem and git, `logs_root` below isolates the database, and
neither touches the session's own context.

Sessions run in the checkout the suite is started from — a worktree of this
repo, not a stripped-down fixture — against the real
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
