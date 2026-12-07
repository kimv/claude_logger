---
type: guide
description: The single authority for every name the code and the vault share — the `events`, `file_reads`, `usage_limits` and `compactions` table columns, the named tuples each reads back as, and the stored `UNKNOWN_*` markers. Open it before renaming a column, adding a query, or changing a marker.
audience: claude
status: active
mirrors:
  - panel/repository/event_repository.py
  - panel/repository/file_read_repository.py
  - panel/repository/usage_limit_repository.py
  - panel/hook/status_line.py
  - panel/repository/compaction_repository.py
  - panel/hook/compaction.py
  - panel/values.py
  - panel/config.py
  - panel/hook/claude_hook.py
  - panel/hook/lineage_record.py
  - .claude/skills/notes/vault.py
---

# Data types

Every name the code and this vault must agree on, in one place. **This note is
the authority**: when it and the code disagree, the code is what changes — see
[[noteWins]].

The first cell of every row is the bare identifier, in backticks. That shape is
the contract a checker reads; do not put anything else in the first column.

`mirrors:` in the frontmatter names the code these tables govern.

## What is in here

One note rather than several, deliberately — the value of a single authority is
that there is one place to look and one target for the drift check. It is meant
to be entered by search, not read end to end: `vault.py find "AgentTotals"`
returns the exact table row and its line number without loading the note at
all. Jump to the section you need.

| Section | Holds |
| --- | --- |
| The panel's tables → `events` table columns | Every column of the `events` table, its SQL type and what it holds |
| The panel's tables → `file_reads` table columns | Every column of the `file_reads` table, its SQL type and what it holds |
| The panel's tables → `events` read shapes | The seven named tuples an `events` query reads back as, and the query behind each |
| The panel's tables → `file_reads` read shapes | `Entry` and `AgentTotals` |
| The panel's tables → `usage_limits` table columns | Every column of the `usage_limits` table, its SQL type and what it holds |
| The panel's tables → `usage_limits` read shapes | `Entry` and `LimitReading` |
| The panel's tables → `compactions` table columns | Every column of the `compactions` table, its SQL type and what it holds |
| The panel's tables → `compactions` read shapes | `Entry` and `Compaction` |
| The panel's tables → Stored markers | Every `UNKNOWN_*` and marker constant, its stored value, and where it is defined |
| The vault's own vocabulary | `type`, `status`, `kind` and the other frontmatter values, and the TODO tags |
| Code to feature | Which code file belongs to which feature note |
| Environment and config | The environment variables the panel reads |

## The panel's tables

All four tables are declared in `panel/repository/`, one `TableSchema` each,
with the CREATE, the INSERT, the SELECT and the row type generated from it — so
a column's name, type and position are stated once in the code, and the tables
below are the only other place they appear. All four live in one database file,
`panel-v3.db` while the schema version is 3, kept where [[perUserDataFolder]]
says, go through `panel/repository/sqlite.py`,
and are never joined: the panel folds `events` and `file_reads` in Python on `agent_id`
([[foldInPython]]), `usage_limits` names no agent at all, and `compactions` is
read one session at a time for the page alone. Rows are never
deleted. In `events` and `file_reads` only `at`, `session_id` and `agent_id`
are NOT NULL — a row that cannot name its session and agent has nowhere to go
on the panel; a `usage_limits` row needs no session, only the four columns a
reading cannot be drawn without; a `compactions` row needs every column but its
two figures. A table that changes shape raises `VERSION` in
`panel/repository/schema_version.py`, and the database gets a file of its own
under the new number rather than being altered — [[versionInFileName]] has the
four steps. A new table raises nothing, since its first insert creates it.

### `events` table columns

Declared in `panel/repository/event_repository.py`. One row per hook event the
panel cares about, written by `panel/hook/claude_hook.py`. The event's name is
not stored: a row says who was heard from and what it cost, not what happened.

| Column | SQL | Holds |
| --- | --- | --- |
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Row order; the later row wins a disagreement |
| `at` | TEXT NOT NULL | UTC ISO stamp from `panel/clock.py`, which sorts as text |
| `session_id` | TEXT NOT NULL | The Claude Code session |
| `session_name` | TEXT | What that session is called. A marker until Claude Code has named it |
| `agent_id` | TEXT NOT NULL | The agent that fired the event. `MAIN_AGENT_ID` for the main thread |
| `agent_name` | TEXT | Its given name, else its spawn's task `description`, else its agent type. NULL for an ordinary main thread, which has none |
| `parent_agent_id` | TEXT | The spawner. NULL for a genuine root, a marker when unresolved |
| `model` | TEXT | What the agent in `agent_id` ran as |
| `effort` | TEXT | The effort it ran at: a level, `none`, or `UNKNOWN_EFFORT` |
| `skill` | TEXT | The skill this event reached for, on a skill row; NULL on every other row |
| `context_tokens` | INTEGER | How full that agent's context was when the row was written. NULL when nothing measured it |
| `start_source` | TEXT | Why the session started, off the `SessionStart` payload's `source` field: `startup`, `resume`, `clear`, `compact`, `fork` or `rewind`. NULL on every other row, and on the skill rows the loader writes beside it |
| `project` | TEXT | Where that agent was, off the payload's `cwd`: `<project>`, or `<project>/<worktree>` inside `.claude/worktrees/`. NULL when the payload named no directory — [[projectAboveSession]] |

`context_tokens` has no marker: every integer a reader might use for "nothing
observed" is one an agent could genuinely be at, so an unmeasured row is NULL —
[[contextMeasuredReadsEstimated]]. `start_source` is the one thing a row says
about *what happened* rather than who was heard from, and it is there because a
`compact` row is the only record of a boundary the panel can cut at —
[[cutAtTheCompaction]].

### `file_reads` table columns

Declared in `panel/repository/file_read_repository.py`. One row per file read,
written by `panel/hook/file_read.py` after the read's own `events` row; why it
is a table of its own is [[readInOwnTable]].

| Column | SQL | Holds |
| --- | --- | --- |
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Row order; what sorts siblings on the panel |
| `at` | TEXT NOT NULL | UTC ISO stamp, the same format `events.at` uses |
| `session_id` | TEXT NOT NULL | The Claude Code session |
| `agent_id` | TEXT NOT NULL | The agent that read. `MAIN_AGENT_ID` for the main thread |
| `parent_agent_id` | TEXT | The spawner of that agent — the same three-way distinction `events` draws. What the panel builds its tree from |
| `tool_name` | TEXT | `Read`, `Grep`, `Glob` or `Bash` |
| `file_path` | TEXT | The file as the call named it, or NULL when none could be picked out |
| `chars` | INTEGER | Characters that reached the context, or NULL when unmeasured |
| `read_range` | TEXT | Which part of the file the row is about — `lines 40-99`, `first 20 lines`, `matching lines only` — or NULL for the whole of it. Off the response for a `Read`, off the call for the rest |
| `estimate_of` | TEXT | Which text `chars` counted: NULL for a file's own content, `output` for what a command printed |

`chars` is the one measurement; tokens are derived from it at render, per
family, by `panel/model_family.py`'s `tokens` — [[tokensPerCharacter]]. NULL is
"not measured", never "measured as nothing": an empty output is a real `0`.
`chars` counts the text the call put in front of the model, not the size of
the file it came from — [[measureWhatReachedContext]], which also says what
`estimate_of` and `read_range` mean once the figure is no longer a bound. The main thread is identified by `agent_id`
and never by `parent_agent_id` — [[orphanAgentPlacement]].

### `events` read shapes

Every query in `panel/repository/event_repository.py` takes an open connection
and reads back a tuple of one named type, folded in SQL only as far as
GROUP BY takes it. Which value wins when an agent's rows disagree is
`panel/claims.py`'s judgement, not the repository's.

| Shape | Fields | Query |
| --- | --- | --- |
| `AgentSkill` | `agent_id`, `skill` | `skills_by_agent` — one per distinct skill, in first-use order, cut at `kept_from` |
| `AgentModel` | `agent_id`, `model`, `last_id` | `models_by_agent` — one per distinct model |
| `AgentEffort` | `agent_id`, `effort`, `last_id` | `efforts_by_agent` — one per distinct effort |
| `AgentName` | `agent_id`, `agent_name`, `session_name`, `last_id`, `project`, `first_id` | `names_by_agent` — one per distinct trio of names and project |
| `AgentContext` | `agent_id`, `context_tokens`, `last_id` | `context_by_agent` — already one per agent: the newest measurement supersedes |
| `AgentSeen` | `agent_id`, `parent_agent_id` | `agents_by_session` — what puts an agent on the tree before it has read anything |
| `AgentCompactions` | `agent_id`, `count` | `compactions_by_agent` — one per agent that compacted, in the order each first did |
| `SessionSeen` | `session_id`, `last_at` | `sessions_last_seen` — one per session, with its newest row's `at`, newest first: what `--search` lists |

`last_id` is the newest row carrying that value: an agent has one model and
one name, so two values are one row being wrong rather than two facts, and the
later row saw more. A `project` is the exception, since an agent moves:
`first_id`, the oldest row carrying it, is what says where a session started.
`sessions_active_since(connection, cutoff_iso)` returns the
session ids whose newest row is at or after the cutoff, in first-seen order;
`file_read_repository` answers the same question over its own table, and
`sessions_last_seen` too, in the same `SessionSeen`.
`compaction_boundary(connection, session_id)` returns the `at` of that
session's newest `start_source = 'compact'` row, or None, and is what
`skills_by_agent`'s and `totals_by_agent`'s optional `kept_from` is given —
[[cutAtTheCompaction]]. `compactions_by_agent(connection, session_id)`
counts the session's `compact` rows per agent, none for a session that never
compacted: the main thread's count is what the session line's `compacted 2×`
prints, and each subagent's is what its own line prints.

### `file_reads` read shapes

`Entry` is one row, column by column above, and is what the hook appends.
`AgentTotals` is what the panel polls — one per distinct (`agent_id`,
`parent_agent_id`) pair, in the order each pair was first seen, over the reads
made at or after `totals_by_agent`'s optional `kept_from`
([[cutAtTheCompaction]]):

| Field | Holds |
| --- | --- |
| `agent_id`, `parent_agent_id` | The pair the rows were grouped on |
| `files` | How many reads |
| `chars` | Characters summed over the measured reads; NULL when none was, never zero |
| `unmeasured` | How many reads carry a NULL `chars` — what prints the `+` |
| `first_id` | The earliest row's id — what orders siblings |
| `last_read_at` | The newest row's `at` — what the footer clock shows |

### `usage_limits` table columns

Declared in `panel/repository/usage_limit_repository.py`. One row per limit
window a status line payload names, written by `panel/hook/status_line.py`,
plus the session, the week and each model's week asked of a headless Claude
Code ([[fableWeekFromGetUsage]]), reshaped by `panel/hook/model_limits.py` and
written the same way by `panel/hook/model_week_ask.py`; why those two sources
is [[usageFromStatusLine]].

| Column | SQL | Holds |
| --- | --- | --- |
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Row order |
| `at` | TEXT NOT NULL | UTC ISO stamp from `panel/clock.py`, when the status line or the ask ran |
| `session_id` | TEXT | The session whose status line reported the window, or claimed the minute the ask ran in |
| `limit_window` | TEXT NOT NULL | The `rate_limits` key the payload named the window under — `five_hour`, `seven_day`, `spend_limit` — or `seven_day_<model>` for a model's week from the `/usage` body, `seven_day_fable` |
| `used_percentage` | REAL NOT NULL | How much of the window is used, 0 to 100 |
| `resets_at` | INTEGER NOT NULL | When the window resets, in the epoch seconds the payload gave, an asked window's rounded to the minute — the one stamp not stored as ISO text |
| `asked` | INTEGER NOT NULL | 1 when a headless Claude Code's `/usage` body gave the reading, 0 when a status line payload did — where each window's readings are cut |

### `usage_limits` read shapes

`Entry` is one row, column by column above, and is what the status line
appends. `live_readings(connection, now_epoch)` hands back one `LimitReading`
— `limit_window`, `used_percentage`, `resets_at` — per window and reset still
ahead of `now_epoch`, carrying the highest percentage written since the
window's newest asked row, or ever when none was asked. `panel/usage_row.py`
maps `five_hour`, `seven_day` and `seven_day_fable` onto the `session`, `week`
and `Fable` slots, each at its window's latest reset.

### `compactions` table columns

Declared in `panel/repository/compaction_repository.py`. One row per
compaction an agent's transcript shows with a call after it, written by
`panel/hook/compaction.py` from whichever hook event sees it first; why a table
of its own, and why these two figures, is [[compactionsInOwnTable]].

| Column | SQL | Holds |
| --- | --- | --- |
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Row order |
| `at` | TEXT NOT NULL | The `compact_boundary` record's `timestamp` in the UTC ISO form `panel/clock.py` stores — when the compaction happened, not when the row was written |
| `session_id` | TEXT NOT NULL | The session that compacted |
| `agent_id` | TEXT NOT NULL | Whose context was compacted. `MAIN_AGENT_ID` for the main thread |
| `boundary_uuid` | TEXT NOT NULL UNIQUE | The `compact_boundary` record's `uuid` — UNIQUE, so a compaction every later hook offers again lands once |
| `context_before` | INTEGER | `compactMetadata.preTokens`, Claude Code's own count of the context it compacted. NULL when the record names none |
| `context_after` | INTEGER | The prompt of the first call after the boundary, measured as `events.context_tokens` is |

### `compactions` read shapes

`Entry` is one row, column by column above, and is what the hook appends.
`Compaction` — `agent_id`, `at`, `context_before`, `context_after` — is what
`by_session(connection, session_id)` reads back: one session's compactions,
oldest first, which `panel/poll.py` carries on the tick as
`SessionPoll.compaction_contexts` and `panel/page.py` groups by agent.

### Stored markers

The stored value and where it is defined. Every *reason* each one appears is
[[unknownLogValues]], and how the panel draws each is
[[unknownLogValues#How the markers print]]. `panel/values.py` declares the
first nine; the rest belong to the module that writes them.

| Constant | Stored value | Defined in |
| --- | --- | --- |
| `UNKNOWN_PARENT_AGENT_ID` | UNKNOWN_PARENT_AGENT_ID | `panel/values.py` |
| `PARENT_CLAIM_NOT_FOUND` | The claim found no match | `panel/values.py` |
| `PARENT_CLAIM_CONTRADICTED` | The claim was contradicted | `panel/values.py` |
| `UNKNOWN_MODEL` | UNKNOWN_MODEL | `panel/values.py` |
| `UNKNOWN_EFFORT` | UNKNOWN_EFFORT | `panel/values.py` |
| `UNKNOWN_SESSION_NAME` | UNKNOWN_SESSION_NAME | `panel/values.py` |
| `UNKNOWN_AGENT_NAME` | UNKNOWN_AGENT_NAME | `panel/values.py` |
| `UNKNOWN_SKILL_NAME` | UNKNOWN_SKILL_NAME | `panel/values.py` |
| `MAIN_AGENT_ID` | ---MAIN AGENT--- | `panel/values.py` |
| `NO_EFFORT` | none | `panel/hook/lineage_record.py` |
| `OUTPUT_ESTIMATE` | output | `panel/repository/file_read_repository.py` |

`UNRESOLVED_PARENT_MARKERS`, in `panel/values.py`, is the first three, grouped
so callers ask `is_unresolved_parent` rather than testing three equalities.
`MAIN_AGENT_ID` is **not** a marker — a scraper that treats every
screaming-snake string constant in `values.py` as one will pick it up wrongly.

## The vault's own vocabulary

Hardcoded in `.claude/skills/notes/vault.py` and documented in
[[notesStandards]]. The comment above `TYPES` there says "keep the two in
sync"; this table is what makes that checkable rather than hoped for.

| Value | Kind | Used for |
| --- | --- | --- |
| `feature` | `type` | A feature entry note |
| `todo` | `type` | Open work, not done |
| `decision` | `type` | Settled, with the reasoning |
| `acceptance` | `type` | Given-when-then scenarios |
| `prompt` | `type` | A prompt handed to Claude |
| `guide` | `type` | Orientation, written to be read whole |
| `reference` | `type` | Mirrors external docs, thinly |
| `index` | `type` | A TODO file |
| `open` | `status` | Not started |
| `active` | `status` | In force, or in progress |
| `done` | `status` | Finished |
| `dropped` | `status` | Abandoned |
| `bug` | `kind` | Todos only |
| `cleanup` | `kind` | Todos only |
| `feature` (kind) | `kind` | Todos only |
| `adrs` | subfolder | Settled — architectural decision records |
| `todos` | subfolder | Open work — not settled |
| `promptsForClaude` | subfolder | Prompts |
| `acceptanceCriteria` | subfolder | Scenarios — [[acceptanceCriteriaFolder]] |
| `[bug]` | TODO tag | A defect |
| `[feat]` | TODO tag | New behaviour |
| `[chore]` | TODO tag | Maintenance |
| `[manual-test]` | TODO tag | Built, awaiting a hand check |
| `[automated-test]` | TODO tag | Built, awaiting a test |
| `description` | frontmatter key | One line on what the note covers and when you would need it — what `map` prints |
| `ENTRY_MAX_LINES` | `vault.py` constant | The entry-note body budget `check` warns past, currently 120 |
| `PRIVATE` | `vault.py` constant | Vault-relative paths `vault.py` ignores entirely, currently `local.md` |

## Code to feature

Which feature folder owns which code. A module under no feature, or a feature
naming code that is gone, is drift.

| Feature | Code |
| --- | --- |
| `telemetry` | `panel/panel.py`, `poll.py`, `tree.py`, `claims.py`, `cost.py`, `model_family.py`, `panel_format.py`, `ansi.py`, `placement.py`, `project_name.py`, `panel/repository/file_read_repository.py`, `panel/hook/file_read.py`, `bash_read.py`, `read_window.py`, `status_line.py`, `model_limits.py`, `model_week_ask.py`, `headless_usage.py`, `compaction.py`, `launcher_install.py`, `panel/usage_row.py`, `panel/recent_sessions.py`, `panel/session_list.py`, `panel/session_picker.py`, `panel/other_versions.py`, `panel/version_notice.py`, `panel/launcher.py`, `panel/release.py`, `panel/setup/`, `panel/repository/usage_limit_repository.py`, `compaction_repository.py` |
| `logger` | `panel/repository/sqlite.py`, `schema.py`, `schema_version.py`, `event_repository.py`, `panel/values.py`, `panel/clock.py`, `panel/config.py`, `panel/claude_config.py`, `panel/atomic_file.py`, `panel/private_folder.py` — the `events` table and the storage under both tables. The log line and its tailers that note describes are not on `v2` |
| `hook` | `panel/hook/claude_hook.py`, `transcript.py`, `payload.py`, `tool_output.py`, `skill_command.py`, `.claude/hooks/skill-loader-session-start.py` |
| `agentIds` | `panel/hook/identity.py`, `spawns.py`, `effort.py`, `lineage_repository.py`, `lineage_record.py`, `lineage_fold.py` |
| `skills` | `.claude/skills/`, `skills/setup/` |
| `architecture` | `.claude/skills/notes/vault.py` — the checks these decisions specify |

`skills` and `architecture` both reach into `.claude/skills/`: `skills` owns
what a skill is for, `architecture` owns what `vault.py` checks. See
[[skillVsNote]].

## Environment and config

| Name | Read by | Overrides |
| --- | --- | --- |
| `CLAUDE_HARNESS_LOGS_ROOT` | `panel/config.py` | The directory holding the database, default `db` in the data root; the file's name stays the schema version's |
| `CLAUDE_HARNESS_LINEAGE_ROOT` | `panel/config.py` | The lineage sidecar directory, default `lineage` in the data root |
| `CLAUDE_CONFIG_DIR` | `panel/claude_config.py` | Claude Code's own directory, default `~/.claude` — where `settings.json` is set up |
| `CLAUDE_CODE_EXECPATH` | `panel/hook/headless_usage.py` | The Claude Code asked for the Fable week, default `claude` on the `PATH` — [[fableWeekFromGetUsage]] |
| `VAULT_DIR` | `.claude/skills/notes/vault.py` | Which vault is read |

The data root is `panel/` for a checkout that keeps a `panel/db`, and
`~/.claude-panel/` for every other copy — [[perUserDataFolder]]. A relative
override resolves against `panel/`, not the caller's working directory. `--db` on `panel/panel.py` names the database file directly and wins
over the first. A directory either of the first two names is made `0700` when
it is missing, like the ones in `~/.claude-panel/` — [[ownerOnlyFolder]].

## Related
- [[unknownLogValues]] — why each marker appears, cause by cause
- [[architecture]] — the decisions behind this note
- [[projectOverview]] — which file holds what
