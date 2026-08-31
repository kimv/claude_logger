---
type: guide
description: The single authority for every name the code and the vault share — the `logs` and `file_reads` table columns, the `ClaudeEvent` members, and the stored `UNKNOWN_*` markers with their short forms. Open it before renaming a column, adding an event type, or changing a marker.
audience: claude
status: active
mirrors:
  - logger/log_store.py
  - logger/file_read_store.py
  - logger/log_format.py
  - logger/claude_events.py
  - logger/logger.py
  - logger/logs.config
  - logger/hook/claude_hook.py
  - logger/log_values.py
  - logger/hook/lineage_record.py
  - guardrail/commit_guard_hook.py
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

One note rather than nine, deliberately — the value of a single authority is
that there is one place to look and one target for the drift check. It is meant
to be entered by search, not read end to end:
`vault.py find "Skill Triggered"` returns the exact table row and its line
number without loading the note at all. Jump to the section you need.

| Section | Holds |
| --- | --- |
| The log domain → `logs` table columns | Every column of the `logs` table, its SQL type and what it holds |
| The log domain → `file_reads` table columns | Every column of the `file_reads` table, its SQL type and what it holds |
| The log domain → `logs` read shapes | The two namedtuples a `logs` query reads back as |
| The log domain → `ClaudeEvent` members | Every event member and the title it renders as |
| The log domain → Stored markers and their short forms | Every `UNKNOWN_*` and marker constant, its stored value, its short form, and where it is defined |
| The vault's own vocabulary | `type`, `status`, `kind` and the other frontmatter values, and the TODO tags |
| Code to feature | Which code file belongs to which feature note |
| Environment and config | The environment variables and config keys the harness reads |

## The log domain

### `logs` table columns

Declared in `logger/log_store.py`, as one `TableSchema` the CREATE, the INSERT,
the SELECT and both records are generated from — so a column's name, type and
position are stated once in the code, and the table below is the only other
place they appear. Rows are never deleted.

| Column | SQL | Holds |
| --- | --- | --- |
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Row order, and what a reader resumes from |
| `logged_at` | TEXT NOT NULL | ISO timestamp — formats in `logger/time_utils.py` |
| `session_id` | TEXT | The Claude Code session. NULL only if a caller passed none |
| `session_name` | TEXT | What that session is called. A marker until Claude Code has named it |
| `agent_id` | TEXT | The agent that logged. `MAIN_AGENT_ID` for the main thread |
| `agent_name` | TEXT | What that agent is called: its given name, else its agent type. NULL for an ordinary main thread, which has none |
| `parent_agent_id` | TEXT | The spawner. NULL for a genuine root, a marker when unresolved |
| `model` | TEXT | What the agent in `agent_id` ran as |
| `effort` | TEXT | The effort that agent ran at |
| `tag` | TEXT NOT NULL | Defaults to `default_log_tag` |
| `message` | TEXT NOT NULL | The line itself |
| `title` | TEXT | A `ClaudeEvent` value from the table below, or NULL |
| `subtitle` | TEXT | Qualifier under the title, or NULL |
| `context_tokens` | INTEGER | How full the context of the agent in `agent_id` was when the row was written. NULL when nothing measured it |

`model` and `effort` are added by `_LATER_COLUMNS` to a database that predates
them — see [[modelEffortColumns]]. `session_name` and `agent_name`
join them there for the same reason — see
[[sessionAgentNameColumns]], and
[[namesNotOnPayload]] for where each is read from.

`context_tokens` joins them as the fifth, and is the reason `_LATER_COLUMNS` is
a mapping of name to type rather than a tuple: it is the first added column
that is not TEXT. It has no `UNKNOWN_` marker in the table below because the
column is an integer and every number a reader might use for "nothing observed"
is also a number an agent could genuinely be at — so an unmeasured row is NULL.
See [[contextMeasuredReadsEstimated]].

### `file_reads` table columns

Declared in `logger/file_read_store.py`, the same way and in the same database
file as `logs`, under the same connection settings — both go through
`logger/sqlite_store.py`, which is the only place a declared schema is run. One row per file read, written by
`logger/hook/file_read.py` after the read's own `logs` line; why it is a table
of its own is [[readInOwnTable]]. Rows are never deleted.

| Column | SQL | Holds |
| --- | --- | --- |
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Row order, and what a reader resumes from |
| `read_at` | TEXT NOT NULL | ISO timestamp — the same format `logged_at` uses |
| `session_id` | TEXT | The Claude Code session. What `file_read_tail.py` takes as its optional argument, and prints in full as a column |
| `agent_id` | TEXT | The agent that read. `MAIN_AGENT_ID` for the main thread, which is what `--main-only` matches |
| `parent_agent_id` | TEXT | The spawner of the agent in `agent_id`. NULL for the main thread, a marker when unresolved — the same three-way distinction `logs` draws. What `session_panel.py` builds its tree from |
| `tool_name` | TEXT | `Read`, `Grep`, `Glob` or `Bash` |
| `file_path` | TEXT | The file as the call named it, or NULL when none could be picked out |
| `sonnet_tokens` | INTEGER | Estimated Sonnet cost of what was read, or NULL when unmeasured |
| `opus_tokens` | INTEGER | Estimated Opus cost of what was read, or NULL when unmeasured |
| `read_range` | TEXT | Which part of the file the call asked for — `lines 40-99`, `first 20 lines`, `matching lines only` — or NULL for the whole of it |
| `estimate_of` | TEXT | What the two estimates are of: NULL for the file, `output` when no file could be measured and what the call printed was measured instead |

The two estimates are NULL together and never apart: NULL is "not measured",
never "measured as nothing". Both come from `vault_doctor/token_estimate.py`
— [[tokensPerCharacter]].

`estimate_of` is what makes those figures readable. A call that named no file —
a Bash pipeline, a Glob, a Grep over a directory — is costed from its own
output rather than left NULL, and this column says so, which is why the session
page prints `output only` in the `read` column for such a row. NULL there is
the ordinary case and not a gap. Both estimates are NULL only when neither the
file nor the output could be measured. See [[outputMeasuredWhenNoFile]].

`read_range` never changes those two figures: they stay the whole file's cost
even for a read that took twenty lines of it, and this column is what says the
bound is loose. NULL here is an answer and not a gap — the call asked for the
whole file — which is why the session page prints `whole file` rather than the
em dash every other absent value gets. Which calls count, and why the estimate
is not scaled down, is [[partialReadsNamedNotDeducted]].

`parent_agent_id`, `read_range` and `estimate_of` are added by `_LATER_COLUMNS`
to a database that predates them, the same way `logs` gains `model` and
`effort`. A row
written before `parent_agent_id` existed holds NULL, which the column alone
cannot tell from the main thread's genuine NULL — so the main thread is
identified by `agent_id` and never by this column. See
[[orphanAgentPlacement]].

### `file_reads` read shapes

`file_reads` reads back as three namedtuples, all declared in
`logger/file_read_store.py`. `Entry` is one row, listed column by column above,
and is what `file_read_tail.py` walks. `AgentTotals` is one agent's reads
folded to a single row — what `session_panel.py` polls and prints on each
agent's line. `AgentRead` is the third shape and the newest:

| Field | Holds |
| --- | --- |
| `id` | The row's own id, which is also what orders these |
| `read_at` | When the read happened, as the ISO the table stores |
| `agent_id` | The agent that read |
| `tool_name` | `Read`, `Grep`, `Glob` or `Bash` |
| `file_path` | The file as the call named it, or NULL |
| `read_range` | The window asked for, or NULL for the whole file |
| `sonnet_tokens`, `opus_tokens` | The estimate, either side |
| `estimate_of` | Whether those are of the file (NULL) or of the call's output |

One row per read rather than one per agent, unfolded on purpose: it answers
"what, exactly, went in" where `AgentTotals` answers "what is the total". It is
the seventh thing `session_panel.poll` returns and the only one the frame never
draws — the click-through page lists it, since a panel line has room for a
count and not for a hundred paths. See [[foldInPython]].

### `logs` read shapes

`logs` reads back as five namedtuples, all declared in `logger/log_store.py`.
`Entry` is one row, listed column by column above. The other four are one agent
each, folded across however many of its rows carried the answer, and each is
what one of the session panel's queries returns.

`AgentMessage` is one distinct message an agent logged under one title — what
`messages_by_agent` returns, and what `session_panel.py` draws the skills line
under each agent from.

| Field | Holds |
| --- | --- |
| `agent_id` | The agent the rows came from |
| `message` | The message itself, distinct within that agent |
| `first_id` | The `logs.id` the message first appeared on — what orders these |
| `uses` | How many rows carried it |

The title is not a field: the caller named it in the query and every row shares
it. See [[foldInPython]].

`AgentSeen` is one distinct parent an agent claimed — what `agents_by_session`
returns, and the shape that puts an agent on the panel's tree before it has
read anything, since `file_reads` has no row for an agent that has read
nothing. It carries both a `first_id` and a `last_id`: the later row settles
which parent wins, and the first says when the agent was first heard from. See
[[orphanAgentPlacement]].

`AgentContext` is how full one agent's context was when it was last measured,
and is the odd one of the five: it is already folded to one row per agent,
because a context size is a measurement rather than a claim and the newest
simply supersedes the one before it. Its `last_id` is the row it was measured
on. Where the other three hand `agent_claims.py` the material for a judgement,
this hands it an answer — [[contextMeasuredReadsEstimated]].

`AgentModel` is one distinct `model` an agent's rows named, and `AgentName` one
distinct pair of `agent_name` and `session_name` they carried. Both end in
`last_id`, the `logs.id` of the latest row carrying that value, rather than
`first_id`: an agent has one model and one name, so two values are one row
being wrong rather than two facts, and the later row saw more. That is the same
rule `AgentSeen`'s parent is settled by. Which of them wins is
`agent_claims.py`'s judgement and not the store's — see
[[costedByModelRan]] and
[[sessionAgentNameColumns]].

### `ClaudeEvent` members

`logger/claude_events.py`. The value is what lands in the `title` column.

| Member | Title |
| --- | --- |
| `SESSION_START` | Session Start |
| `SKILL_TRIGGERED` | Skill Triggered |
| `SUBAGENT_SPAWNED` | Subagent Spawned |
| `SUBAGENT_START` | Subagent Start |
| `SUBAGENT_WORK_DONE` | Subagent Work Done |
| `MAIN_AGENT_WORK_DONE` | Main Agent Work Done |
| `SESSION_END` | Session End |
| `PERMISSION_REQUEST` | Permission Request |
| `FILE_READ` | File Read |
| `GUARDRAIL_VIOLATION` | Guardrail Violation |

### Stored markers and their short forms

The stored value, and what a log line prints. Every *reason* each one appears
is [[unknownLogValues]] — that note is the causes, this table is the names.
`logger/log_values.py` declares the first eight, which are the spellings no one
table owns; the rest belong to the module that writes them.

| Constant | Stored value | Short form | Defined in |
| --- | --- | --- | --- |
| `UNKNOWN_PARENT_AGENT_ID` | UNKNOWN_PARENT_AGENT_ID | `nullParent` | `log_values.py` |
| `PARENT_CLAIM_NOT_FOUND` | The claim found no match | `noMatch` | `log_values.py` |
| `PARENT_CLAIM_CONTRADICTED` | The claim was contradicted | `contradicted` | `log_values.py` |
| `UNKNOWN_MODEL` | UNKNOWN_MODEL | `nullModel` | `log_values.py` |
| `UNKNOWN_EFFORT` | UNKNOWN_EFFORT | `nullEffort` | `log_values.py` |
| `UNKNOWN_SESSION_NAME` | UNKNOWN_SESSION_NAME | `unnamed` | `log_values.py` |
| `UNKNOWN_AGENT_NAME` | UNKNOWN_AGENT_NAME | `unnamed` | `log_values.py` |
| `MAIN_AGENT_ID` | ---MAIN AGENT--- | (boxed to `agt0`) | `log_values.py` |
| `MISSING_SESSION_ID` | — render only | `noSession` | `log_format.py` |
| `MISSING_AGENT_ID` | — render only | `noAgent` | `log_format.py` |
| `NO_EFFORT` | none | none | `hook/lineage_record.py` |
| `UNKNOWN_SKILL_NAME` | UNKNOWN_SKILL_NAME | not shortened | `hook/claude_hook.py` |
| `UNKNOWN_TOOL_NAME` | UNKNOWN_TOOL_NAME | not shortened | `hook/claude_hook.py` |

`UNRESOLVED_PARENT_MARKERS`, in the same module, is the first three, grouped so
callers ask `log_values.is_unresolved_parent` rather than testing three
equalities. `MAIN_AGENT_ID` is **not** a marker — a scraper that treats every
screaming-snake string constant in `log_values.py` as one will pick it up
wrongly.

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
| `logger` | `logger/logger.py`, `log_store.py`, `log_values.py`, `sqlite_store.py`, `table_schema.py`, `log_format.py`, `log_tail.py`, `claude_events.py`, `log_levels.py`, `time_utils.py` |
| `telemetry` | `logger/file_read_store.py`, `logger/file_read_tail.py`, `logger/hook/file_read.py`, `logger/hook/bash_read.py`, `logger/hook/read_window.py`, `logger/session_panel.py`, `logger/session_poll.py`, `logger/session_tree.py`, `logger/agent_claims.py`, `logger/agent_lineage.py`, `logger/session_cost.py`, `logger/session_panel_format.py`, `logger/session_page.py`, `logger/session_page_format.py`, `logger/page_anchors.py` |
| `hook` | `logger/hook/claude_hook.py`, `logger/hook/transcript.py`, `logger/hook/hook_payload.py`, `logger/hook/tool_output.py` |
| `agentIds` | `logger/hook/agent_ids.py`, `logger/hook/agent_spawns.py`, `logger/hook/agent_effort.py`, `logger/hook/agent_origin.py`, `logger/hook/lineage_store.py`, `logger/hook/lineage_record.py`, `logger/hook/lineage_fold.py`, `logger/hook/live_lineage_check.py` |
| `guardrail` | `guardrail/commit_guard_hook.py`, `guardrail/git_commands.py`, `guardrail/attempts.py` |
| `vaultDoctor` | `vault_doctor/token_estimate.py`, `vault_doctor/check_notes_integrity.py` |
| `testing` | `tests/` |
| `skills` | `.claude/skills/` |
| `architecture` | `.claude/skills/notes/vault.py` — the checks these decisions specify |

`skills` and `architecture` both reach into `.claude/skills/`: `skills` owns
what a skill is for, `architecture` owns what `vault.py` checks. See
[[skillVsNote]].

## Environment and config

| Name | Read by | Overrides |
| --- | --- | --- |
| `CLAUDE_HARNESS_LOGS_ROOT` | `logger/logger.py` | `logs_root_path` |
| `CLAUDE_HARNESS_LINEAGE_ROOT` | `logger/logger.py` | `lineage_root_path` |
| `CLAUDE_HARNESS_GUARDRAIL_ROOT` | `guardrail/attempts.py` | Failure-count root, default `./attempts` |
| `VAULT_DIR` | `.claude/skills/notes/vault.py` | Which vault is read |
| `default_db_file_name` | `logger/logs.config` | `app.db` |
| `logs_root_path` | `logger/logs.config` | `./logs_output` |
| `lineage_root_path` | `logger/logs.config` | `./lineage` |
| `default_log_tag` | `logger/logs.config` | `INFO` |

`CLAUDE_HARNESS_GUARDRAIL_ROOT` is the one this note was written to catch: it
existed in the code and in no note at all.

## Related
- [[unknownLogValues]] — why each marker appears, cause by cause
- [[architecture]] — the decisions behind this note
- [[projectOverview]] — which file holds what
