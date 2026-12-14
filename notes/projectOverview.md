---
type: guide
description: What this repo is, where every code file lives under `panel/`, and the exact commands to run the session panel and its tests. The fastest way back in when cold on the project.
audience: claude
status: active
---

# Project overview

Orientation for this repo: what it is, where the code lives, how to run and
test it. Read this first, then [[TODO]] for what is open. Vault conventions are
in [[notesStandards]], how the code itself is shaped is [[codeStandards]], and
the human-facing map is [[vaultGuide]].

## What it does

A live session panel for Claude Code. Claude Code fires [[hook]] scripts on
session, subagent and tool events; one script, `panel/hook/claude_hook.py`,
writes what each event says to a SQLite database, and `panel/panel.py` reads
that database once a second and draws every session that has spoken recently as
its agent tree — who spawned whom, how full each agent's context is, and what
its file reads cost in tokens. That panel is [[telemetry]]'s, and it is the
whole product.

Four tables hold everything. `events` is one row per hook event: the agent that
fired it, its parent, the model and effort it ran as, the skill it reached for,
and how full its context was — the ids are [[agentIds]]. `file_reads` is one
row per file read, naming the file and the characters read, from which the
panel derives a token figure per model family — [[readInOwnTable]] says why the
two are apart. `usage_limits` is one row per subscription limit window Claude
Code's status line reports or a headless Claude Code is asked for, which the
frame's top row draws —
[[usageFromStatusLine]]. `compactions` is one row per compaction, with how full
the context was either side of it, which the click-through page lists —
[[compactionsInOwnTable]]. Nothing formats anything on the way in: the tables store facts,
one column per field, and the panel makes every rendering decision on the way
out. Column by column they are in [[dataTypes]].

Nothing here prints to a hook's stdout, because Claude Code feeds that back
into the model's context: the hook writes rows and echoes nothing.

The repo is also the `claude-panel` plugin, which is how the panel reaches a
machine that has no checkout — [[pluginRegistersHooks]].

## Where things are

A lookup table, not a reading list — find the one file the task needs and open
that one. What is *inside* them — the columns, the markers, the environment
variables — is [[dataTypes]].

| Path                                       | Holds                                                                                                                                |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------ |
| `panel/values.py`                          | The stored vocabulary every column shares — the `UNKNOWN_*` markers, the unresolved-parent set, `MAIN_AGENT_ID`.                     |
| `panel/clock.py`                           | `now_iso()`, the UTC stamp every table stores, `footer_clock()`, a stored stamp read back as local `ddMMMYY-hh:mm`, `reset_clock()`, a limit's reset as local `Ddd hh:mm`, and `stored_iso()`, a transcript's `Z` stamp in the stored form.               |
| `panel/config.py`                          | Where the database and the lineage sidecars live — the checkout's own `panel/db` or `~/.claude-panel/` — and the two environment variables that move them — [[perUserDataFolder]]. |
| `panel/release.py`                         | Which release a copy of the code is, read from its `plugin.json` as numbers.                                                         |
| `panel/launcher.py`                        | The file a session start copies to `~/.claude-panel/` as `panel.py` and `status_line.py`: it runs that script of whichever copy of the code `code_root` names, and as the status line prints what the one kept from before prints — [[launcherFollowsCode]]. |
| `panel/claude_config.py`                   | Where Claude Code keeps its own files: `~/.claude`, `CLAUDE_CONFIG_DIR` overriding.                                                  |
| `panel/atomic_file.py`                     | `swap_in()`: a file replaced in one step, through a temp file renamed over it.                                                       |
| `panel/private_folder.py`                  | `make()`: a directory the panel keeps something in, made `0700` with every level missing above it, and left as it is when it is already there — [[ownerOnlyFolder]]. |
| `panel/setup/set_up.py`                    | What `/claude-panel:setup` runs: the status line registered, the `claude-panel` command linked, `--remove` to undo both, and the report of it — [[setupKeepsStatusLine]]. |
| `panel/setup/settings_file.py`             | Claude Code's user `settings.json`: read, and rewritten only behind a dated copy in `~/.claude-panel/backups/`.                      |
| `panel/setup/status_line_setting.py`       | What the `statusLine` entry becomes on a setup or a removal, and the entry kept from before in `previous_status_line.json`.          |
| `panel/setup/command_link.py`              | The `claude-panel` link in `~/.local/bin`, made only when that directory is on the `PATH`.                                           |
| `panel/placement.py`                       | The one lineage rule the hook and the tree share: which id is the main thread, which parent value cannot be hung under anything.     |
| `panel/model_family.py`                    | Which figure family a model id bills as, the family word the panel prints, and `tokens(chars, family)`.                              |
| `panel/model_word.py`                      | The two letters and the colour a family prints as on a frame — `Ha`, `So`, `Op`, `Fa` — and the red `??` for one nothing recorded.    |
| `panel/short_number.py`                    | `short()`: a figure above a thousand cut to one decimal and a scale letter — `1.0k`, `383.4k`, `2.0M`, `1.0B`.                        |
| `panel/claims.py`                          | Which of an agent's disagreeing rows wins — one precedence rule over both tables — the folded read totals, and where a session and its agents run. |
| `panel/project_name.py`                    | What the `project` column holds: a directory as `<project>` or `<project>/<worktree>`, off the path alone — [[projectAboveSession]]. |
| `panel/cost.py`                            | Each agent's billed figure and the per-family sums the footer prints.                                                                |
| `panel/tree.py`                            | The tree behind the panel: settled rows in, agents arranged. Where an orphan hangs and why.                                          |
| `panel/top_agents.py`                      | Which agents a session tree draws when it holds more than five, and how many it left out.                                            |
| `panel/recent_sessions.py`                 | Every recorded session, newest first, with its name, context, compactions and subagent count: what `--search` lists — [[searchPicksSession]]. |
| `panel/session_list.py`                    | The rows of that list: each session's label and figures lined up, coloured, and cut to the pane.                                     |
| `panel/session_picker.py`                  | The numbered list `--search` prints a page at a time, the question under it, and the session the answer picks.                       |
| `panel/scroll.py`                          | Which lines of a searched session's frame are on screen when it is taller than the pane, the footer kept at the foot — [[searchPicksSession]]. |
| `panel/keys.py`                            | The keys that scroll it, read off the terminal unechoed while the panel waits between polls.                                         |
| `panel/usage_row.py`                       | The frame's top row: each subscription limit's percentage and when it resets, and which reading of a window wins. |
| `panel/other_versions.py`                  | Which databases of another schema version, beside the one watched, took a write inside the window — [[versionInFileName]]. |
| `panel/version_notice.py`                  | The yellow line under the usage row for each of those: restart the panel, or `/reload-plugins` in the sessions. |
| `panel/ansi.py`                            | The eleven terminal colours and `paint()`.                                                                                           |
| `panel/panel_format.py`                    | What one frame looks like — box drawing, the three right-aligned columns, colour, what gets cut when the pane is narrow.             |
| `panel/poll.py`                            | The database half of a tick: which sessions to draw, `SessionPoll`, every list one session's tree needs, read on one connection as one snapshot, and `usage_readings`, the usage limits still live. |
| `panel/panel.py`                           | The terminal driver: the pane, the redraw decision, the frame and the command line — [[panelOwnsPane]], [[panelInTerminator]].       |
| `panel/page.py`                            | The click-through page an id opens: one section per agent, its full id, the context either side of each compaction, and every read it made with the part asked for and what it cost. |
| `panel/hyperlink.py`                       | OSC 8 — the escape that makes an id clickable, the `file://` URI it opens, and what `--hyperlink auto\|always\|never` decides.           |
| `panel/repository/sqlite.py`               | The one `sqlite3` import: WAL for the writer, read-only for the panel, and the one place a declared schema is applied.               |
| `panel/repository/schema.py`               | `TableSchema` — a table's columns stated once, and the CREATE, INSERT, SELECT and row type generated from them.                      |
| `panel/repository/schema_version.py`       | `VERSION`, raised whenever a table changes shape, and the database file name that states it — [[versionInFileName]].                  |
| `panel/repository/event_repository.py`     | The `events` table: `append`, and every question the panel asks of it, each answered as a named tuple.                               |
| `panel/repository/file_read_repository.py` | The `file_reads` table: `append`, the per-agent totals, and which sessions read recently.                                            |
| `panel/repository/usage_limit_repository.py` | The `usage_limits` table: `append`, and the readings whose reset is still ahead — the highest under each reset since the window's newest asked one. |
| `panel/repository/compaction_repository.py` | The `compactions` table: `append`, refused for a boundary already written, and one session's compactions oldest first. |
| `panel/hook/status_line.py`                | The status line command: every `rate_limits` window of its payload as a `usage_limits` row, nothing printed, and once a minute the `/usage` ask started without waiting for it. |
| `panel/hook/model_limits.py`               | The `/usage` body's session, week and each model's week — the Fable slot — shaped as status line windows, and the stamp that claims the minute. |
| `panel/hook/model_week_ask.py`             | The detached child the status line starts: asks for the `/usage` body and stores its windows as asked, printing nothing — [[fableWeekFromGetUsage]]. |
| `panel/hook/headless_usage.py`             | `claude -p --safe-mode` asked for `get_usage` over stream-json, and the `/usage` body read out of its reply. No module sends anything itself. |
| `panel/hook/claude_hook.py`                | The single entry point every registered hook runs, and `log_skill` for the skill loader hook.                                        |
| `panel/hook/launcher_install.py`           | What `SessionStart` keeps in `~/.claude-panel/`: the launcher and the `code_root` file, moved only to a copy that is not an earlier release. |
| `panel/hook/identity.py`                   | `Identity` — the eight identity columns of a row, settled once.                                                                      |
| `panel/hook/effort.py`                     | What effort an agent ran at: payload, then record, then this event's own silence.                                                    |
| `panel/hook/spawns.py`                     | Which event reveals which lineage edge, and the records that write it down.                                                          |
| `panel/hook/lineage_repository.py`         | The append-only lineage file, one per session, read back folded — [[agentIds]].                                                      |
| `panel/hook/lineage_record.py`             | The words one lineage record is written in, and the shapes it reads back as.                                                         |
| `panel/hook/lineage_fold.py`               | Which of an agent's lineage records wins, and what the survivors say.                                                                |
| `panel/hook/transcript.py`                 | The main thread's model and effort, a subagent's model off its own transcript, both names and the context figure, read off the tail of the transcript, and the compactions it went through, searched for in its last 8 MiB. |
| `panel/hook/payload.py`                    | `HookPayload` — the dict Claude Code writes to stdin, named once and read without ever raising.                                      |
| `panel/hook/file_read.py`                  | Which file a finished call read, how many characters of it reached the context, and the `file_reads` row saying so.                  |
| `panel/hook/compaction.py`                 | The `compactions` row for each compaction the agent's transcript shows with a call after it, offered by every event that writes an `events` row. |
| `panel/hook/bash_read.py`                  | What a shell command read, in command order — syntax only, never the disk.                                                           |
| `panel/hook/read_window.py`                | `ReadWindow`: how a partial read is named, in the words `read_range` stores.                                                         |
| `panel/hook/tool_output.py`                | How much of what a finished tool call handed back was actually shown to the model.                                                   |
| `panel/hook/skill_command.py`              | Whether a typed prompt is a skill's slash command, and what that skill is called.                                                    |
| `panel/**/*_test.py`                       | Tests, next to the code they cover.                                                                                                  |
| `panel/conftest.py`                        | The `HOME` of its own every test runs under, so none writes the real `~/.claude-panel/`, and the umask of `0` a test can ask for.    |
| `panel/privacy_test.py`                    | Holds the package to no module that reaches the network or names `.credentials.json`, one path to the headless ask, and one module that makes the panel's directories — [[fableWeekFromGetUsage]], [[ownerOnlyFolder]]. |
| `panel/per_user_folder_test.py`            | Holds whatever writes to `~/.claude-panel/` first, the plugin's hook included, to leaving every directory in it `0700`.              |
| `panel/readme_test.py`                     | Holds `README.md` to the commands, paths and address the code and the manifests use.                                                 |
| `README.md`                                | What a coworker reads: install, update and uninstall, what is stored and never stored, and the one thing sent.                       |
| `LICENSE`                                  | MIT, the licence `plugin.json` names.                                                                                                |
| `.claude-plugin/plugin.json`               | The plugin's manifest: its name, `claude-panel`, and the `version` that is the update key — [[pluginRegistersHooks]].                 |
| `.claude-plugin/marketplace.json`          | The marketplace listing that one plugin, at the repo root.                                                                           |
| `hooks/hooks.json`                         | Which Claude Code hooks call `claude_hook.py` on a machine the plugin is installed on.                                               |
| `skills/setup/SKILL.md`                    | The one skill the plugin ships, `/claude-panel:setup`: three steps around `panel/setup/set_up.py`. |
| `~/.claude/settings.json`                  | The same registrations for a checkout run in place, and the status line command `status_line.py`, machine-wide — [[hooksAreUserWide]]. |
| `.claude/hooks/skill-loader.py` | Loads the skills named on its command line into every agent's context, and writes each one's skill row through `claude_hook.log_skill`. Wired by a `SessionStart` and a `SubagentStart` entry in `.claude/settings.json`. |
| `.claude/skills/`                          | Skills. `notes/SKILL.md` and `notes/vault.py` drive this vault; `release/cut_release.py` releases the plugin from `main`.              |
| `notes/`                                   | This vault. The product owner: [[notesStandards]].                                                                                   |

Written output is `db/panel-v3.db` (plus the `-wal` and `-shm` files SQLite keeps
beside it) and `lineage/<session id>.jsonl` for the records behind the parent
agent id — see [[agentIds]]. The database's name changes with the schema
version, `db/panel-v4.db` next. In this checkout both sit under `panel/`,
gitignored; an installed copy keeps them in `~/.claude-panel/` —
[[perUserDataFolder]]. Both roots move with `CLAUDE_HARNESS_LOGS_ROOT` and
`CLAUDE_HARNESS_LINEAGE_ROOT`. Every stamp stored is UTC; only the footer clock
is local.

## Run it

The hook runs itself, wired to `SessionStart`, `Stop`, `SubagentStart`,
`SubagentStop`, `UserPromptSubmit`, `PreToolUse` on the `Skill` and `Agent`
tools and `PostToolUse` on `Agent`, `Read`, `Grep`, `Glob` and `Bash`.

On this machine `~/.claude/settings.json` does the wiring. That file is outside
this repo and so outside version control, and every command names the script
absolutely, so every session on the machine writes this checkout's database —
[[hooksAreUserWide]]. On a machine without a checkout the plugin does it, from
`hooks/hooks.json` — [[pluginRegistersHooks]]:

```
/plugin marketplace add kimv/claude_logger
/plugin install claude-panel@claude-panel
/claude-panel:setup
```

The usage row on top of the frame needs one more entry in `settings.json`, the
status line command. Here it is written by hand — [[usageFromStatusLine]] has
the JSON — and on an installed copy `/claude-panel:setup` registers it and
links the `claude-panel` command — [[setupKeepsStatusLine]]. Until it is
there, every slot of the row prints `null`. The `Fable` slot fills once a
minute from a headless `claude` on the `PATH` — [[fableWeekFromGetUsage]].

The panel draws every session that has written anything in the last minute,
one tree each, or one session, named or picked off a list, for as long as it
runs — [[oneTreePerSession]], [[searchPicksSession]], [[panelOwnsPane]]:

```bash
python3 panel/panel.py                            # Ctrl+C to stop
python3 panel/panel.py <session id>               # just that one
python3 panel/panel.py --search                   # pick a recent one, drawn with every subagent
python3 panel/panel.py --window 5 --interval 2    # minutes back, seconds between polls
python3 panel/panel.py --db /elsewhere/panel.db
```

Piped, it prints plain frames without colour or escapes. A machine with no
checkout starts it as `claude-panel`, or as `python3 ~/.claude-panel/panel.py`
where the setup could not link that command; both take the same arguments and
work from the first session after the install — [[launcherFollowsCode]].

To replay a hook without a real event, pipe a payload into it:

```bash
echo '{"hook_event_name":"SessionStart","session_id":"s1"}' \
  | python3 panel/hook/claude_hook.py
```

Nothing in the hook may disrupt a session, so every failure is caught, printed
on one stderr line, and exited from with status 0 — a silent hook means an
exception was swallowed, not that nothing fired.

## Test it

```bash
python3 -m pytest panel -q
```

`panel/pytest.ini` sets `python_files = *_test.py` and `python_functions = G_*`
and puts the repo root on the path, so every test imports `panel.*` the way the
code does. Test names are `G_<premise>_W_<action>_T_<assert>`. Tests write real
databases under pytest's `tmp_path` and assert on what is read back, rather
than mocking storage.

## Open work

[[TODO]] holds only what belongs to no single feature; everything else lives in
that feature's own `<feature>TODO.md`, and `vault.py todo` reads them together.
The features on this branch are [[telemetry]] — the panel and the `file_reads`
table — [[hook]], [[agentIds]], [[skills]] and [[architecture]],
how the vault itself is shaped.
