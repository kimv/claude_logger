"""The SQLite table every file read is written to, with what it cost to read.

One table, `file_reads`, in the same database the `logs` table lives in. They
are separate because they answer separate questions: `logs` records what
happened in a session, and this records what reading cost it — which is
telemetry rather than logging, and belongs to the feature that measures a
session rather than to the one that narrates it. Keeping them apart is also
what lets a read be counted without the DEBUG rows in `logs` having to be kept
forever, and what keeps a token estimate out of a table that stores only facts
the harness observed directly.

A read still writes its `logs` row as well. That line is part of the shape of a
session and reads in order beside the events around it; this row is the same
event measured, and is read on its own by file_read_tail.py.

session_id and agent_id are on every row, so a read is traceable to the session
it happened in and to the exact agent — main thread or a subagent at any depth
— that made it, without a lookup. They are the two columns file_read_tail
filters on.

parent_agent_id came later, and holds what the `logs` column of the same name
holds for the same agent: NULL for the main thread, which has no spawner, one
of log_values.UNRESOLVED_PARENT_MARKERS when a parent should exist and the
lineage map could not name it, and otherwise the id of the agent that spawned
this one. Two ids say which agent read; the third is what lets those agents be
arranged into the tree session_panel.py draws, without joining to `logs`.

A row written before that column existed holds NULL for it, which is
indistinguishable from the main thread's genuine NULL by the column alone —
so nothing reads the main thread off this column. It is read off agent_id,
which holds MAIN_AGENT_ID and always did. See session_tree.py.

read_range says which part of the file the call asked for, and is NULL when it
asked for the whole thing. It exists because the two token columns beside it
always estimate the *whole* file: a Read given an offset, a `head`, a `tail` or
a line-ranged `sed` all put a fraction of that into the context, and without
this column a row saying "18,000 tokens" for a twenty-line window is
indistinguishable from one that really did read the file. The estimate is left
as the whole file's cost — it is the upper bound worth budgeting against — and
this column is what lets a reader see that the bound is loose. See
notes/features/telemetry/adrs/partialReadsNamedNotDeducted.md.

sonnet_tokens and opus_tokens are an estimate of what the file costs to read,
from vault_doctor/token_estimate.py, and they are INTEGER because that is what
an estimate rounds to. Both are NULL together when no file could be measured —
a Glob that read no file's contents, a Grep over a whole directory, a Bash
command whose file this could not pick out, or a file that could not be opened
as text. NULL there means "not measured", never "measured as nothing", which is
the same distinction the `logs` table draws between a NULL and a marker.

Rows are never deleted, for the same reason `logs` rows are not: the point of a
table is that a question can span days.

The connection handling, the WAL settings and the schema-on-demand retry are
sqlite_store.py's, shared with `log_store.py`. Nothing here may disrupt a
session, so a failed append is a False and an unreadable database is no rows.
"""

from collections import namedtuple

import sqlite_store

# One row, in the order the columns are declared. A namedtuple rather than
# sqlite3.Row so a caller reads entry.file_path without knowing it came from
# SQL — the same shape log_store.Entry has, for the same reason.
Entry = namedtuple(
    "Entry",
    "id read_at session_id agent_id parent_agent_id tool_name file_path "
    "sonnet_tokens opus_tokens read_range")

# What each agent in one session read, and what it cost — one row per agent
# rather than one per read. This is what session_panel.py polls; the Entry
# above is what file_read_tail.py walks. Two shapes because they are two
# questions: a tail asks what happened next, a panel asks what the total is.
#
# `unmeasured` counts the reads under this agent that carried no estimate, so
# a total can say it is a floor rather than silently reading as the whole cost.
# One counter covers both models, because the two estimates are NULL together
# and never apart.
AgentTotals = namedtuple(
    "AgentTotals",
    "agent_id parent_agent_id files sonnet_tokens opus_tokens unmeasured "
    "first_id last_read_at")

# One read, as the session page lists it: which agent made it, what it named,
# and what that cost. A third shape beside the two above because it is a third
# question — not "what happened next" and not "what is the total", but "what,
# exactly, went in". The panel prints the total and the page prints these.
#
# `read_range` is what part of the file the call asked for, or None for the
# whole of it. It is carried here rather than folded into the estimate for the
# reason in notes/features/telemetry/adrs/partialReadsNamedNotDeducted.md: the
# estimate stays the whole file's cost and this says the read was smaller.
AgentRead = namedtuple(
    "AgentRead",
    "id read_at agent_id tool_name file_path read_range sonnet_tokens "
    "opus_tokens")

_COLUMNS = ("id, read_at, session_id, agent_id, parent_agent_id, tool_name, "
            "file_path, sonnet_tokens, opus_tokens, read_range")

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS file_reads (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    read_at       TEXT NOT NULL,
    session_id    TEXT,
    agent_id      TEXT,
    parent_agent_id TEXT,
    tool_name     TEXT,
    file_path     TEXT,
    sonnet_tokens INTEGER,
    opus_tokens   INTEGER,
    read_range    TEXT
)
"""

# Almost every question asked of this table is about one session, so that is
# the one index worth its write cost. Ordering is the primary key's job. The
# exception is sessions_active_since below, which groups the whole table and
# uses no index at all — see the note there for why that is affordable.
_CREATE_INDEX = ("CREATE INDEX IF NOT EXISTS file_reads_by_session "
                 "ON file_reads(session_id)")

# Columns added after the table already existed in the wild. A database made
# before they did has every other column and none of these, so the schema step
# adds whichever are missing rather than assuming a fresh file — the same
# treatment log_store.py gives `model` and `effort`, for the same reason.
# Names are module constants and never come from a caller, so interpolating
# them into the statement is safe where a value never would be.
_LATER_COLUMNS = ("parent_agent_id", "read_range")
_TABLE_INFO = "PRAGMA table_info(file_reads)"
_ADD_COLUMN = "ALTER TABLE file_reads ADD COLUMN {} TEXT"

_INSERT = """
INSERT INTO file_reads (read_at, session_id, agent_id, parent_agent_id,
                        tool_name, file_path, sonnet_tokens, opus_tokens,
                        read_range)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
"""

_SELECT_SINCE = ("SELECT {} FROM file_reads WHERE id > ? ORDER BY id".format(
    _COLUMNS))
_SELECT_LATEST_ID = "SELECT MAX(id) FROM file_reads"

# One session's reads, folded to one row per agent. Grouped by the parent as
# well as the agent, rather than by the agent alone, because one agent can
# legitimately have rows disagreeing about its parent: rows written before
# parent_agent_id existed hold NULL, rows written after hold whatever the
# lineage map could name at the time, and a claim that read as unresolved
# early in a session can resolve later. Which of those groups wins is a
# judgement, so the SQL does not make it — session_tree.py folds them.
#
# The two SUMs skip NULLs, which is exactly the trap: three measured reads and
# two unmeasured ones sum to the three, silently, as though the other two had
# cost nothing. The third SUM counts them, so a total can say so. A SUM over
# nothing but NULLs is itself NULL rather than 0, and that is kept — "nothing
# here was measured" is not "measured as nothing", the same distinction the
# columns themselves draw.
#
# A NULL or empty agent_id is dropped: a row that cannot say who read is a row
# the tree has nowhere to put. A NULL session_id is dropped by the equality
# alone, since NULL equals nothing.
_SELECT_TOTALS_BY_AGENT = """
SELECT agent_id,
       parent_agent_id,
       COUNT(*),
       SUM(sonnet_tokens),
       SUM(opus_tokens),
       SUM(CASE WHEN sonnet_tokens IS NULL THEN 1 ELSE 0 END),
       MIN(id),
       MAX(read_at)
FROM file_reads
WHERE session_id = ? AND agent_id IS NOT NULL AND agent_id <> ''
GROUP BY agent_id, parent_agent_id
ORDER BY MIN(id)
"""

# One session's reads, one row per read, oldest first. What the session page
# lists under each agent, where totals_by_agent above is what the panel prints
# on each agent's line.
#
# Two queries over the same rows rather than one, because they fold to
# different shapes and only one of them is wanted every second: the panel needs
# the totals on every poll and the page needs these only when it is rewritten.
# Ordered by id and not by read_at, so two reads in the same millisecond keep
# the order they were written in — the same ordering totals_by_agent groups by.
#
# The same agent_id filter as the totals: a row that cannot say who read is a
# row the page has nowhere to put, exactly as it is a row the tree cannot place.
_SELECT_READS_BY_AGENT = """
SELECT id, read_at, agent_id, tool_name, file_path, read_range,
       sonnet_tokens, opus_tokens
FROM file_reads
WHERE session_id = ? AND agent_id IS NOT NULL AND agent_id <> ''
ORDER BY id
"""

# Which sessions have been active lately, oldest session first. What the panel
# resolves when it is run with no session named — see session_panel.py.
#
# The window is tested with HAVING over the group rather than with a WHERE over
# the rows, so that ORDER BY MIN(id) is the id of the session's first read ever
# rather than of its first read inside the window. Under a WHERE that id would
# climb as the window slid forward, and the sessions on a panel redrawn once a
# second would reorder underneath whoever was reading it — the same reason the
# agents inside one tree are ordered by first read and never by most recent.
#
# MAX(read_at) is a text comparison, which is what every read_at comparison
# here already is: the column holds what time_utils.current_iso wrote, and that
# format sorts as text.
#
# No index covers this, so it is a scan and a group over the whole table rather
# than over one session's rows. That is the same bet the panel already makes
# every second — see notes/features/telemetry/adrs/panelCountsEverySecond.md —
# and this runs once per poll rather than once per session drawn.
_SELECT_SESSIONS_ACTIVE_SINCE = """
SELECT session_id
FROM file_reads
WHERE session_id IS NOT NULL AND session_id <> ''
GROUP BY session_id
HAVING MAX(read_at) >= ?
ORDER BY MIN(id)
"""


def append(db_path, read_at, session_id=None, agent_id=None,
           parent_agent_id=None, tool_name=None, file_path=None,
           sonnet_tokens=None, opus_tokens=None, read_range=None):
    """One read, as a row. Returns whether it was written.

    read_at is the only field a row cannot do without. Everything else is
    stored as NULL when absent, because a read this could say less about is
    still a read that happened, and a row saying which agent read something
    unnameable is worth more than no row at all.

    parent_agent_id is optional in a second sense as well: the main thread has
    no parent, so NULL there is the answer rather than a gap. An agent whose
    parent should exist and could not be resolved passes a marker instead —
    see log_values.UNRESOLVED_PARENT_MARKERS — so the two never read alike.

    read_range is NULL for a call that asked for the whole file, which is the
    ordinary case, and a short phrase naming the window otherwise. It never
    changes the two estimates beside it: those stay the whole file's cost, and
    this is what says the read was smaller than they claim.
    """
    values = (read_at, session_id, agent_id, parent_agent_id, tool_name,
              file_path, sonnet_tokens, opus_tokens, read_range)
    return sqlite_store.insert(db_path, _INSERT, values, _create_schema)


def read_since(db_path, last_id):
    """Every read recorded after last_id, oldest first.

    Unfiltered by session on purpose: file_read_tail advances its cursor over
    every row it sees and drops the ones belonging to other sessions itself,
    the same way log_tail drops rows below its level floor. A cursor that
    skipped rows would re-read them on every poll.
    """
    return sqlite_store.read(db_path, _SELECT_SINCE, (last_id,),
                             _rows_to_entries, [])


def latest_id(db_path):
    """The id of the last read recorded, or 0 when there are none.

    Where the tailer starts, so that it prints what happens next rather than
    replaying everything that already has.
    """
    return sqlite_store.read(db_path, _SELECT_LATEST_ID, (),
                             _first_value_or_zero, 0)


def totals_by_agent(db_path, session_id):
    """What each agent in one session read, and what it cost.

    A list of AgentTotals, oldest agent first — ordered by the id of each
    group's first read, which is the order a person watching saw those agents
    start. A new agent therefore appears below its siblings rather than pushing
    into the middle of a panel that is being redrawn.

    Re-aggregated in full on every call rather than kept as a running total
    from a cursor. The table is small — a busy session is a few hundred reads,
    and the whole aggregate costs under a millisecond against the index
    `file_reads_by_session` already provides — and a count that is recomputed
    cannot drift from the rows it describes.

    A database that cannot be read is no agents, the same as everywhere else
    here: a panel that cannot reach the table draws an empty session, and a
    session that never ran and a database that is momentarily busy look alike
    for the one second until the next poll.
    """
    return sqlite_store.read(db_path, _SELECT_TOTALS_BY_AGENT, (session_id,),
                             _rows_to_totals, [])


def reads_by_agent(db_path, session_id):
    """Every read in one session, oldest first, as a list of AgentRead.

    One row per read rather than one per agent, which is the difference between
    this and totals_by_agent: the panel has a line per agent and prints the
    total, the session page has the whole page and lists what was actually
    read. Grouping is left to the caller, since the page draws them under the
    agents of a tree it has already built.

    A database that cannot be read is no reads, the same as every other read
    here: the page lists nothing under an agent whose count says otherwise for
    the one second until the panel polls again.
    """
    return sqlite_store.read(db_path, _SELECT_READS_BY_AGENT, (session_id,),
                             _rows_to_reads, [])


def sessions_active_since(db_path, since):
    """The sessions with a read at or after `since`, oldest session first.

    `since` is an ISO timestamp of the kind the table stores. Ordered by the id
    of each session's first read ever, not its first read inside the window, so
    a session keeps its place on the panel as the window slides forward and a
    session that starts while the panel is running appears below the ones
    already drawn.

    A database that cannot be read is no sessions, the same as every other read
    here: the panel draws an empty frame for the one second until it polls
    again.
    """
    return sqlite_store.read(db_path, _SELECT_SESSIONS_ACTIVE_SINCE, (since,),
                             _rows_to_session_ids, [])


def _rows_to_entries(rows):
    return [Entry(*row) for row in rows]


def _rows_to_session_ids(rows):
    return [row[0] for row in rows]


def _first_value_or_zero(rows):
    """MAX(id) over an empty table is a single row holding NULL, not no rows."""
    if not rows or rows[0][0] is None:
        return 0
    return rows[0][0]


def _rows_to_totals(rows):
    return [AgentTotals(*row) for row in rows]


def _rows_to_reads(rows):
    return [AgentRead(*row) for row in rows]


def _create_schema(connection):
    """The table, its index, and any column added since this file was made."""
    with connection:
        connection.execute(_CREATE_TABLE)
        connection.execute(_CREATE_INDEX)
        for column in sqlite_store.missing_columns(
                connection, _TABLE_INFO, _LATER_COLUMNS):
            connection.execute(_ADD_COLUMN.format(column))
