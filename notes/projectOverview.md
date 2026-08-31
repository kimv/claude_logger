---
type: guide
description: What this repo is, where every code file lives, and the exact commands to run and test it. The fastest way back in when cold on the project.
audience: claude
status: active
---

# Project overview

Orientation for this repo: what it is, where the code lives, how to run and
test it. Read this first, then [[TODO]] for what is open. Vault conventions are
in [[notesStandards]], how the code itself is shaped is [[codeStandards]], and
the human-facing map is [[vaultGuide]].

## What it does

A logging harness for Claude Code. Claude Code fires [[hook]] scripts on
session and subagent events; each one writes a single row through the
[[logger]] to a SQLite table, so a session and the subagents under it can be
read back afterwards. Every row carries three ids — session, agent, parent
agent — which is what [[agentIds]] is about, the model and effort that agent
was running as, which is [[modelEffortColumns]], and the session and
that agent said in words, which is [[sessionAgentNameColumns]].

A file read is the one event that writes twice. Its `logs` line puts it in
order beside everything else, and a second row goes to the `file_reads` table
in the same database, naming the file and estimating what it cost to read —
that one is [[telemetry]]'s, and [[readInOwnTable]] says
why the two are apart.

The table stores facts and no formatting, one column per field. Printing it is
`logger/log_tail.py`, which polls once a second and renders each new row:

```
<time>[ <title>]
<agent id>/<agent name> | <session id>/<session name> | <parent agent id> | <model>/<effort>
<tag> -> <message>
```

The id line is unlabelled — the four fields are always in that order, so
position says what an `id=` style prefix would, and the bare `/` inside a field
means "that is": the right half says the left half again, in the form a person
reads. The agent id and parent agent id are boxed to their last four
characters, so those columns line up the same way on every row; the main agent
marker prints as the fixed `agt0` instead, since it has no generated tail to
cut down. The session id prints in full and the two names are cut to twenty
characters — [[sessionAgentNameColumns]]. A title, when the row has one, joins the
time on the first line — nothing separates it from the entry before or
after. The long markers a column can hold print short: `UNKNOWN_MODEL` as
`nullModel`, `The claim found no match` as `noMatch`, and the default `INFO`
tag as `I` — the stored values are unchanged, only the rendering. See
[[unknownLogValues#How the markers print]].

Nothing else prints a log line: the logger writes rows and echoes nothing,
because Claude Code feeds a hook's stdout back into the model's context. Why a
table rather than a daily log file is [[tableNotLogFile]].

## Where things are

A lookup table, not a reading list — find the one file the task needs and open
that one. What is *inside* them — the `logs` columns, the event names, the
markers, the environment variables — is [[dataTypes]].

| Path | Holds |
| --- | --- |
| `logger/logger.py` | `Logger` — a call in, a row out. No formatting. |
| `logger/logs_config.py` | `LogsConfig`: `logs.config` read back as absolute paths, and the two environment variables that override the roots. |
| `logger/log_values.py` | The stored vocabulary every column shares — the `UNKNOWN_*` markers, the unresolved-parent set, `MAIN_AGENT_ID`. |
| `logger/log_store.py` | The `logs` table declared once: its columns, the `LogRow` a writer hands over, the `Entry` a reader gets back, and every question asked of it. |
| `logger/table_schema.py` | `TableSchema` — a table's columns stated once, and the CREATE, INSERT, SELECT and records generated from them. |
| `logger/sqlite_store.py` | The connection handling both tables share: WAL, the busy timeout, read-only readers, and the one place a declared schema is applied. |
| `logger/schema_age.py` | Whether a database is missing a table's later columns, and the sentence both readers say when it is — it names the gap and never migrates it, per [[readInOwnTable]]. |
| `logger/file_read_store.py` | The `file_reads` table: one row per read, with a per-model token estimate and the part of the file the call asked for — [[telemetry]]. |
| `logger/log_format.py` | Every rendering decision for a log line — what a row prints as, including which colour a title takes. |
| `logger/ansi.py` | The nine terminal colours and `paint()`, shared by the log line and the panel. |
| `logger/field_display.py` | How a value is shown beside another: `last4`, the name cut, the field and pair separators, the `null` filler. |
| `logger/db_option.py` | The `--db`/`--env` pair the three tailing scripts share, and the database `--env` resolves to. |
| `logger/log_tail.py` | Polls the `logs` table once a second and prints new rows. The only thing that prints a log line. |
| `logger/file_read_tail.py` | The same, over `file_reads`: bare values, pipe separated, no colour. One session, or every session. |
| `logger/file_read_format.py` | `COLUMNS`: the seven fields a `file_reads` row prints as, in the order `cut -d'|' -f5` depends on. |
| `logger/session_panel.py` | The panel's terminal driver: the pane, the redraw decision, the frame and the command line. One named session, or every session that has logged anything since it opened — [[telemetry]], [[panelInTerminator]]. |
| `logger/session_poll.py` | The panel's database half: which sessions a tick covers, and `SessionPoll` — the seven named lists one tick of a session holds. |
| `logger/session_tree.py` | The tree behind that panel: settled rows in, agents arranged, nothing else. Where an orphan hangs and why. |
| `logger/agent_claims.py` | Which of an agent's disagreeing rows wins — one precedence rule over both tables, and the folded read totals. |
| `logger/session_cost.py` | Which of the two token estimates each agent is billed on, summed per family, as data both renderers format. |
| `logger/agent_lineage.py` | How deep a row is drawn, from its own two id columns — the one rule the log, the read tailer and the tree share. |
| `logger/session_panel_format.py` | What one frame of the panel looks like — box drawing, colour, the OSC 8 hyperlink, what gets cut when the pane is narrow. |
| `logger/session_page.py` | Where the `session-<id>.html` a clicked id opens is written, and the `file://` URL that reaches one agent's row in it. `Pages` holds one per session on the frame. |
| `logger/session_page_format.py` | What that page says: every agent's full id, name and skills, and under it one row per read with the part of the file it asked for. |
| `logger/page_anchors.py` | Every anchor on that page, named once — so a file count and the reads heading it links to cannot disagree. |
| `logger/log_levels.py` | The four levels the `tag` column holds and how they rank, which `--level` filters on. |
| `logger/time_utils.py` | Date and time formats (`ddMMMYY-hh:mm:ss:ms`, and the ISO the table stores), and a stored stamp read back as the first. |
| `logger/logs.config` | Database file name, log and lineage roots, default tag. |
| `logger/logs_manual_tester.py` | Logs every 2 seconds; run it beside `log_tail.py` to see output by hand. |
| `logger/claude_events.py` | `ClaudeEvent` — the events that get logged and their log titles. |
| `logger/hook/claude_hook.py` | The single entry point every registered hook runs. |
| `logger/hook/file_read.py` | Which file a finished call read, what it costs to read, and the `file_reads` row saying so. |
| `logger/hook/bash_read.py` | What a shell command read, in command order — the syntax half, which never touches the disk. |
| `logger/hook/read_window.py` | `ReadWindow`: how a partial read is named, in the words `read_range` stores. |
| `logger/hook/hook_payload.py` | `HookPayload` — the dict Claude Code writes to stdin, named once and read without ever raising. |
| `logger/hook/tool_output.py` | What a finished tool call handed back, flattened to one string — the field both the `out=` on a read's log line and the fallback estimate are measured from. |
| `logger/hook/skill_command.py` | Whether a typed prompt is a skill's slash command, and what that skill is called. |
| `logger/hook/agent_ids.py` | The agent and parent agent ids, the model and the two names, read back out of the lineage map. |
| `logger/hook/agent_spawns.py` | The other half: which event reveals which lineage edge, and the records that write it down. |
| `logger/hook/agent_effort.py` | What effort an agent ran at — the one value the writing half records and the reading half answers with. |
| `logger/hook/agent_origin.py` | `AgentOrigin` — the seven identity columns of a log row, settled once for all three hooks that write one. |
| `logger/hook/lineage_store.py` | The append-only lineage file, one per session, read back as a `SessionLineage` to ask questions of. |
| `logger/hook/lineage_record.py` | The words one lineage record is written in, and the shapes it reads back as. |
| `logger/hook/lineage_fold.py` | Which of an agent's lineage records wins, and what the survivors say. |
| `logger/hook/transcript.py` | The main thread's model and effort, and the session's name and its agent's, read off the tail of its own transcript — the only place any of them is written down. |
| `logger/hook/live_lineage_check.py` | Drives real headless sessions to check the parents they log. Costs tokens; run by hand. |
| `guardrail/commit_guard_hook.py` | The [[guardrail]] hook: run the notes integrity check before a git command that writes history, refuse the first failure, stop the session on the second. |
| `guardrail/git_commands.py` | Whether a shell command runs one of the six guarded git subcommands. |
| `guardrail/attempts.py` | How many checks a session has failed in a row, kept in a file because a hook remembers nothing. |
| `vault_doctor/check_notes_integrity.py` | The check the guardrail runs. Four rules: a TODO note per feature folder, frontmatter on every note, every link resolving, and the standards that need no opinion — [[vaultDoctor]]. |
| `vault_doctor/token_estimate.py` | What every note costs to read, as JSON shaped like `notes/` — [[vaultDoctor]]. |
| `tools/kgit.py` | `kgit`: stage the whole working tree and commit it as `Updated [a, b, c, ...]`. Kim's own shortcut, run by hand outside any session the guardrail hook sees — so it runs `vault_doctor/check_notes_integrity.py` itself first and refuses to stage or commit if the vault fails it. |
| `logger/*_test.py`, `logger/hook/*_test.py` | Tests, next to the code they cover. |
| `vault_doctor/check_notes_integrity_test.py` | One test per integrity rule, each over a throwaway vault. The one unit suite this project still adds to — [[e2eOverUnit]]. |
| `tests/` | End to end tests: drive a real `claude` session, assert on the rows it caused. Seven scenarios, three of them run once per agent — haiku, sonnet low, sonnet medium — so a full run starts twelve sessions, three of which spawn two subagents apiece, and spends real tokens — [[testing]]. |
| `.claude/settings.json` | Which Claude Code hooks call `claude_hook.py`. |
| `.claude/skills/` | Skills. `notes/SKILL.md` and `notes/vault.py` drive this vault. |
| `notes/` | This vault. The product owner: [[notesStandards]]. |

Written output is gitignored: `logger/logs_output/app.db` for real runs (plus
the `-wal` and `-shm` files SQLite keeps beside it and the
`session-<session id>.html` page `session_panel.py` writes there),
`logger/test_logs/` for tests, and `logger/lineage/<session id>.jsonl` for the records behind the
parent agent id — see [[agentIds]]. Both roots can be pointed elsewhere with
`CLAUDE_HARNESS_LOGS_ROOT` and `CLAUDE_HARNESS_LINEAGE_ROOT`, which is how the
live check isolates itself. The `app_<ddMMMYY>.log` files still sitting in
`logs_output/` are what the logger wrote before the table; nothing reads them
now.

## Run it

The hook runs itself — it is already wired into `.claude/settings.json`
for `SessionStart`, `SessionEnd`, `SubagentStart`, `SubagentStop`, `Stop`,
`PermissionRequest`, `UserPromptSubmit`, `PreToolUse` on the `Skill` and `Agent`
tools and `PostToolUse` on `Agent`, `Read`, `Grep`, `Glob` and `Bash`.
The [[guardrail]] rides on the same file, on `PreToolUse` for `Bash`. To watch what a session
writes:

```bash
python3 logger/log_tail.py                        # Ctrl+C to stop
python3 logger/log_tail.py --from-start           # replay the table first
python3 logger/log_tail.py --level info           # without the file reads
```

What those reads cost is the other table, and its own tailer. `file_reads`
spans every session that has ever run, so a session id narrows it to one; with
none named it shows them all, and the session id is a column on every row
either way — see [[telemetry]]:

```bash
python3 logger/file_read_tail.py                  # every session
python3 logger/file_read_tail.py <session id>     # just that one
python3 logger/file_read_tail.py --from-start --main-only
```

For a running total per agent rather than a line per read, the same table has a
panel: one session, drawn as its agent tree and redrawn in place once a second.
Each agent's line carries what it is called beside its id, and the skills it
reached for go on the line under that — both come from `logs` rather than
`file_reads`, folded on the agent id
([[foldInPython]],
[[sessionAgentNameColumns]]). Each
four-character id is a link to a page spelling the full one out and listing
every read behind the count — Ctrl+click in Terminator. See
[[panelOwnsPane]]:

```bash
python3 logger/session_panel.py <session id>      # Ctrl+C to stop
python3 logger/session_panel.py <session id> --hyperlink never
```

To exercise the logger directly instead, in a second terminal:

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

**Every test run belongs in an isolated git worktree, released when the run
ends** — two of the e2e scenarios commit for real, so the main checkout is not
where they belong. See [[testsInReleasedWorktree]].

```bash
cd logger       && python3 -m pytest  # logger and hook
cd vault_doctor && python3 -m pytest  # every notes integrity rule
cd tests        && python3 -m pytest  # 7 scenarios, 12 real sessions, real tokens
cd tools        && python3 -m pytest  # the kgit commit subject, and its vault doctor gate
```

The first is existing coverage only — no new unit tests get added to it; see
[[e2eOverUnit]]. The second is the one exception that decision carries:
the integrity check's rules are predicates over a folder of notes, so each has
a test instead of a paid session. The fourth covers `tools/kgit.py`, which is no
part of the harness: the commit subject is a pure function over a file list,
and the vault doctor gate is tested against a stand-in script rather than the
real `check_notes_integrity.py`, so the test owns no opinion about the vault's
rules — only that kgit reads a pass or fail correctly. Everything else new
is covered by extending the third, [[testing]]'s suite in `tests/`.

The third is [[testing]]: it starts a real headless session and checks what the
hooks logged, so it proves the wiring the other two can only assume. It reads
`logger/` as a library and writes to the live database, separating a run's rows
by the session id the CLI reports rather than by a database of its own.

The wiring itself only a real session can prove, so there is a second, manual
check that starts headless sessions and reads back the parents they logged:

```bash
python3 logger/hook/live_lineage_check.py --model sonnet --model haiku
```

`logger/pytest.ini`, `vault_doctor/pytest.ini`, `tests/pytest.ini` and
`tools/pytest.ini` are separate rootdirs, hence the four runs. Run the first from `logger/`: it
sets
`python_files = *_test.py` and `python_functions = G_*`, and lets the hook
tests import `logger` and `claude_hook` as top level modules. Test names are
`G_<premise>_W_<action>_T_<assert>`. Tests write real databases under
`logger/test_logs/` or pytest's `tmp_path` and assert on what is read back,
rather than mocking storage.

## Open work

[[TODO]] holds only what belongs to no single feature; everything else lives in
that feature's own `<feature>TODO.md`, and `vault.py todo` reads them together.
The features are [[logger]], [[hook]], [[agentIds]], [[skills]],
[[guardrail]], [[testing]], [[architecture]] — how the vault itself is shaped —
[[vaultDoctor]], on the content checks `vault.py check` does not make, so far
one read-cost estimate, plus [[telemetry]], on measuring what a session costs in
tokens, which owns the `file_reads` table and its tailer.
