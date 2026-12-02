---
type: todo
description: Where the panel's per-session project name comes from — why it must be a stored column off the payload's `cwd` rather than derived at render, the basename-with-worktree form, the fold that keeps the first project and follows the newest worktree, what is still open for a subagent's worktree, the files a new `events.project` column touches, and the schema version that column has to raise.
feature: telemetry
status: open
kind: feature
---

# The project name above each session

The panel draws one tree per session, stacked ([[oneTreePerSession]]). Since the
hooks moved to `~/.claude/settings.json` every session on the machine writes the
one database, and [[hooksAreUserWide]] records the cost outright: a worktree's
rows are indistinguishable from any other session's. A frame now spans projects
with nothing on it saying which is which.

The fix is a line above each session's tree naming the project that session ran
in.

## Decided

**The form is the project root's basename, with a worktree named after it.**
`claude_harness` for an ordinary session, `claude_harness/project-name-above-sessions`
for one inside `.claude/worktrees/`. The split is a string operation on the
path — the text before and after `/.claude/worktrees/` — so no `git` call is
needed in the hook, which is the one path that must never slow a session down
([[panelCountsEverySecond]]). A worktree created outside that directory reads as
an ordinary project, which is the honest answer for a path that carries no
marker.

**The project is the first `cwd` the session was seen at.** A `cwd` is not a
fixed property of a session: Claude Code's own documentation states that `cwd`
follows Claude — it becomes the worktree root on entering a worktree and the new
directory after a `cd` — and `/cd` relocates a whole session to another
project's storage. First-seen is the stable choice: a session that moves away
keeps the project it started in. This is the opposite of the newest-wins fold
`session_name` uses ([[foldInPython]]), and deliberately so — a name is
corrected over a session's life, a project is not.

**The worktree part follows the newest `cwd`.** A session that starts in `main`
and then runs `/worktree` would never show the worktree under first-seen, so
only the project is fixed. `claude_harness` becomes
`claude_harness/panel-search-todo` on entering that worktree and
`claude_harness` again on leaving it.

**The line sits above the session line**, spanning the frame rather than
trailing the session label. A trailing name competes for the label budget:
`NAME_LIMIT` is 20 characters and the label floor is 12, so
`claude_harness/project-name-above-sessions` would be cut on any ordinary pane.
A line of its own is not measured against the number columns at all.

## Still open

How a subagent's own worktree is shown is not settled. Neither is whether a
subagent's rows have to be left out of the session's newest-`cwd` fold, so that
a subagent in a worktree does not rename its session.

## It has to be stored, not derived

`cwd` is already on the payload and already parsed — `panel/hook/payload.py`
exposes it, and two callers read it. `panel/hook/skill_command.py` uses it as the
root to test for a project skill, and `panel/hook/file_read.py` uses it as the
base a relative path resolves against. Both throw it away; the seven columns
`panel/hook/identity.py` writes hold nothing about the directory.

Nothing already stored can recover it. Measured over the live database, 23 of
39 sessions carry no absolute path anywhere: 15 have no `file_reads` row at all,
and 8 more have only relative ones, because the row deliberately stores the path
as the call named it rather than the one the measurement opened. The absolute
paths that do exist frequently point outside the project — scratchpad files
under `/tmp`, notes under `~/.claude` — so no majority vote over them holds.

Globbing `~/.claude/projects/*/<session id>.jsonl` does resolve 35 of the 39,
but it is ruled out on the principle [[contextMeasuredReadsEstimated]] already
settled: the panel is a reader over the database and nothing else, which is what
makes `--db` and `--env test` mean anything. It is also lossy — Claude Code
replaces every non-alphanumeric character with `-`, so `claude_harness` comes
back as `claude-harness`.

So the hook resolves the project when it writes the row, and the panel reads a
column like every other figure on the frame.

## What the change touches

A new `project TEXT` column, appended last to the `events` schema tuple so the
positional INSERT keeps its shape:

1. `panel/repository/event_repository.py` — the schema tuple; `Entry`, the
   INSERT and the CREATE follow for free
2. `panel/hook/identity.py` — the field, its resolution, and the `columns` dict
   that `claude_hook.py` splats into `Entry`
3. `panel/repository/event_repository.py` — the read query and the `AgentName`
   named tuple together, since rows map positionally
4. `panel/claims.py` — the per-session fold, first-seen for the project and
   newest for the worktree
5. `panel/tree.py` — the `Tree` field
6. `panel/panel_format.py` — the line above `_session_label`
7. [[dataTypes]] — the column, which is the only other place a name may appear

`file_reads` needs no column: the fold is per session, and `events` already
carries every session the panel draws.

## The column raises the schema version

**Raise `VERSION` in `panel/repository/schema_version.py` as part of this
change**, and record the tables under the new number — [[versionInFileName]]
has the steps. The rows then go to `panel/db/panel-v2.db`, and `panel.db` stays
as it is. `schema_version_test.py` fails until that is done.

## Tests

Function names are `G_<given>_W_<when>_T_<then>`, collected by `python_functions
= G_*` in `panel/pytest.ini`. New cases belong in `identity_test.py` and
`claude_hook_test.py` for the resolution and the written row,
`event_repository_test.py` for the round trip, `claims_test.py` for the
two-part fold mirroring the `session_name` cases, and `panel_format_test.py`
for the drawn line and its narrow-pane behaviour.

Worth scenarios under `acceptanceCriteria/` rather than tests alone: the
worktree form, the session that enters a worktree and leaves it, the session
that `cd`s away, and a row whose `cwd` is missing.
