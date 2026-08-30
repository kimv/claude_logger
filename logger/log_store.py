"""The SQLite table every log entry is written to.

The `logs` table, in the log database — `<logs root>/app.db` by default. Every
field a line is made of gets a column of its own, and no formatting is stored:
no ANSI escapes, no separators, no dashed title banner. What a reader does with
those fields is log_format.py's business, and log_tail.py's.

A missing value is a NULL rather than a marker. session_id and agent_id are
mandatory to a caller and NULL only when one was not passed; parent_agent_id is
NULL for an agent that has no parent, and holds one of UNRESOLVED_PARENT_MARKERS
for one whose parent should exist but could not be worked out. Those three
cases print differently and are read back apart, which is why the distinction
lives in the data rather than in a rendered string.

model and effort say what the agent named in agent_id was running as, on every
row rather than only on the subagent ones — that is what makes "which model
wrote this" a question the table can answer instead of a substring search
through messages. They follow the same three way distinction: NULL when the
caller said nothing about them at all, UNKNOWN_MODEL or UNKNOWN_EFFORT when a
session event should have had one and nothing observed it.

session_name and agent_name are the two ids said in words: what a person calls
this session, and what Claude Code calls the agent in agent_id. They sit beside
the ids rather than replacing them, because an id is what a query joins on and
a name is what a person recognises, and neither does the other's job. Both
follow the same three way distinction again, with one addition: agent_name is
NULL for the main thread of an ordinary session, which has no name at all in
the same way a root agent has no parent.

Rows are never deleted. A log file rotated daily; this does not, because the
point of a table is that a question can span days.

The connection handling, the WAL settings that let concurrent hooks write, and
the schema-on-demand retry are sqlite_store.py's — shared with the `file_reads`
table, which lives in the same database under the same constraints. What is
here is this table alone: its schema, its statements, and the shapes a query
reads back as — an Entry per row for a reader walking the log in order, and an
AgentMessage, AgentModel, AgentName or AgentSeen per agent for one asking what
a whole session did.
"""

from collections import namedtuple

import sqlite_store

# One row, in the order the columns are declared. A namedtuple rather than
# sqlite3.Row so a caller reads entry.title without knowing it came from SQL.
Entry = namedtuple(
    "Entry",
    "id logged_at session_id session_name agent_id agent_name "
    "parent_agent_id model effort tag message title subtitle context_tokens")

# One agent, one distinct message it logged under one title, folded across
# however many times it logged it. What messages_by_agent returns, and a
# different shape from Entry for the same reason file_read_store has two: an
# Entry is what happened next, this is what an agent did over a whole session.
#
# `first_id` is the id of the row it first appeared on, which is what orders
# these; `uses` is how many rows carried it. The title is not on the row
# because the caller named it in the query and every row shares it.
AgentMessage = namedtuple("AgentMessage", "agent_id message first_id uses")

# One agent, one distinct value its rows carried in the `model` column, and the
# id of the last row that carried it. What models_by_agent returns.
#
# Folded to one model per agent by the caller rather than here, because which
# of two values wins is a judgement — a NULL loses to a name whenever the two
# disagree — and session_tree.py is where this project keeps those. `last_id`
# is what the judgement orders by.
AgentModel = namedtuple("AgentModel", "agent_id model last_id")

# One agent and how full its context was the last time anything measured it.
# What context_by_agent returns, and the one of these shapes that is already
# folded: a model or a name is a fact about the agent, so two values are two
# claims for session_tree.py to settle, but a context size is a measurement
# taken over and over and the newest is simply the current one. There is no
# disagreement to hand over, and handing over every distinct value would be
# one row per tool call on a panel that re-reads once a second.
#
# `last_id` is the row it was measured on, kept so a reader can say how stale
# the figure is rather than having to assume it is now.
AgentContext = namedtuple("AgentContext", "agent_id context_tokens last_id")

# One agent, one distinct pair of names its rows carried, and the id of the
# last row that carried them. What names_by_agent returns, and the same shape
# as AgentModel for the same reason: which of two values wins is a judgement,
# and session_tree.py is where this project keeps those.
#
# `session_name` rides along with the agent's own rather than being asked for
# by a query of its own. It is the same column on the same rows under the same
# index, and a session that gained its name partway through has said two
# things about itself exactly the way an agent whose model was observed late
# has — so the two are folded by one rule rather than two.
AgentName = namedtuple("AgentName",
                       "agent_id agent_name session_name last_id")

# One agent, one distinct parent it claimed, and the ids of the first and last
# rows it claimed it on. What agents_by_session returns: every agent that has
# logged anything at all, whether or not it has read a file.
#
# This is the shape that puts an agent on the panel before it has done any
# reading. `file_reads` cannot answer that — an agent with no read has no row
# there — so the parent comes from `logs` for exactly those agents, and
# session_tree.py hangs them by it.
#
# Two ids rather than one because they answer different questions and neither
# can be derived from the other here: `last_id` is what the parent fold orders
# by, so a claim resolved late in a session wins over the marker it carried
# early, and `first_id` says when the agent was first heard from. Unfolded, the
# same as AgentModel and AgentName and for the same reason — which of two
# parents wins is a judgement, and session_tree.py is where those live.
AgentSeen = namedtuple("AgentSeen",
                       "agent_id parent_agent_id first_id last_id")

# What a column holds for a fact a session event should have carried and
# nothing observed, as opposed to the NULL that means the caller never spoke
# about it. Public and defined here because they are values that go into
# columns: callers store them rather than inventing their own markers, and
# log_format prints all three in red. Every reason each one can appear is
# catalogued in notes/Unknown log values.md.
#
# parent_agent_id gets one of three, depending on why the lineage map has no
# edge for the agent, rather than one marker standing in for every cause:
# PARENT_CLAIM_NOT_FOUND when SubagentStart had nothing unclaimed to match
# itself to, PARENT_CLAIM_CONTRADICTED when it did claim a spawn but a later
# tool result proved the claim wrong, and UNKNOWN_PARENT_AGENT_ID as the
# fallback for a genuinely unexpected failure while resolving either.
UNKNOWN_PARENT_AGENT_ID = "UNKNOWN_PARENT_AGENT_ID"
PARENT_CLAIM_NOT_FOUND = "The claim found no match"
PARENT_CLAIM_CONTRADICTED = "The claim was contradicted"
UNKNOWN_MODEL = "UNKNOWN_MODEL"
UNKNOWN_EFFORT = "UNKNOWN_EFFORT"

# The same again for the two names. A session is named by its transcript and
# is nameless until Claude Code has generated a title for it, which is what
# UNKNOWN_SESSION_NAME stands for; UNKNOWN_AGENT_NAME is for a subagent whose
# payload named neither a given name nor even an agent type, which should not
# happen and is written down rather than blanked when it does.
#
# There is no marker for the main thread of an ordinary session, which is
# genuinely nameless the way a root agent genuinely has no parent: agent_name
# is NULL there, and the three way distinction is the same one parent_agent_id
# draws — see notes/Unknown log values.md.
UNKNOWN_SESSION_NAME = "UNKNOWN_SESSION_NAME"
UNKNOWN_AGENT_NAME = "UNKNOWN_AGENT_NAME"

# Every value parent_agent_id can hold when the lineage map could not name a
# parent, as opposed to NULL for a genuine root. log_format checks membership
# in this rather than equality to one literal, so each cause paints red
# without every caller having to enumerate them by hand.
UNRESOLVED_PARENT_MARKERS = (UNKNOWN_PARENT_AGENT_ID, PARENT_CLAIM_NOT_FOUND,
                             PARENT_CLAIM_CONTRADICTED)

# What agent_id holds for the main thread, and what parent_agent_id holds for
# a subagent the main thread spawned directly. Defined here rather than in the
# hook that resolves it, because it is a value stored in a column, like the
# markers above, and log_format reads it too — to tell a direct child of the
# main agent apart from a grandchild when indenting. Three dashes each side, so
# the main thread is unmistakable in the agent id column next to the hex ids of
# the subagents under it.
MAIN_AGENT_ID = "---MAIN AGENT---"

_COLUMNS = ("id, logged_at, session_id, session_name, agent_id, agent_name, "
            "parent_agent_id, model, effort, tag, message, title, subtitle, "
            "context_tokens")

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS logs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    logged_at       TEXT NOT NULL,
    session_id      TEXT,
    session_name    TEXT,
    agent_id        TEXT,
    agent_name      TEXT,
    parent_agent_id TEXT,
    model           TEXT,
    effort          TEXT,
    tag             TEXT NOT NULL,
    message         TEXT NOT NULL,
    title           TEXT,
    subtitle        TEXT,
    context_tokens  INTEGER
)
"""

# Almost every question asked of the log is about one session, so that is the
# one index worth its write cost. Ordering is the primary key's job. The
# exception is sessions_active_since below, which groups the whole table rather
# than one session's rows and uses no index at all.
_CREATE_INDEX = "CREATE INDEX IF NOT EXISTS logs_by_session ON logs(session_id)"

# Columns added after the table already existed in the wild, each with the
# type it is declared as. A database made before they did has every other
# column and none of these, so the schema step adds whichever are missing
# rather than assuming a fresh file. Both names and types are module constants
# and never come from a caller, so interpolating them into the statement is
# safe where a value never would be.
#
# A mapping rather than the tuple this was, because context_tokens is the first
# of them that is not TEXT. SQLite would have stored an integer in a TEXT
# column happily enough and then compared it as text, which is the same trap
# read_at avoids by being written in a format that sorts as text — there is no
# such format for a number, so the column is declared as what it holds.
_LATER_COLUMNS = {"model": "TEXT", "effort": "TEXT", "session_name": "TEXT",
                  "agent_name": "TEXT", "context_tokens": "INTEGER"}
_TABLE_INFO = "PRAGMA table_info(logs)"
_ADD_COLUMN = "ALTER TABLE logs ADD COLUMN {} {}"

_INSERT = """
INSERT INTO logs (logged_at, session_id, session_name, agent_id, agent_name,
                  parent_agent_id, model, effort, tag, message, title,
                  subtitle, context_tokens)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""

_SELECT_SINCE = ("SELECT {} FROM logs WHERE id > ? ORDER BY id".format(
    _COLUMNS))
_SELECT_LATEST_ID = "SELECT MAX(id) FROM logs"

# What each agent in one session logged under one title, folded to one row per
# distinct message. Written for the panel's skills column — one row per skill
# each agent reached for — but stated in terms of a title and a message rather
# than of skills, because this module owns the `logs` table and knows nothing
# about what any particular title means. That is claude_events.py's business,
# and the caller's.
#
# Grouped by the message rather than by the row, because an agent that
# triggered the same skill four times has used one skill, not four; the count
# is kept so a caller that wants the four can still have it.
#
# parent_agent_id is deliberately not selected. It is a bare column under a
# GROUP BY that does not contain it, which SQLite answers from an arbitrary row
# of the group, and this query is not the place to ask: agents_by_session below
# groups by the pair, so the parent is inside its group rather than beside it.
#
# A NULL or empty agent_id is dropped, the same as in file_read_store: a row
# that cannot say which agent it came from is one a per-agent view has nowhere
# to put.
_SELECT_MESSAGES_BY_AGENT = """
SELECT agent_id,
       message,
       MIN(id),
       COUNT(*)
FROM logs
WHERE session_id = ? AND title = ?
  AND agent_id IS NOT NULL AND agent_id <> ''
GROUP BY agent_id, message
ORDER BY MIN(id)
"""

# What each agent in one session ran as, one row per agent and distinct model.
# The panel's third query: it draws one token figure per agent rather than one
# per estimate, and the model is what says which of the two columns in
# `file_reads` is that agent's bill.
#
# No title filter, unlike the query above. model describes the agent named in
# agent_id on every row it appears on — see notes/features/logger/adrs/Model
# and effort as columns.md — so every row of that agent is an answer, and the
# ones that carry a NULL are answers too: they say the writer never spoke.
#
# Grouped by the model as well as the agent, the same shape
# _SELECT_MESSAGES_BY_AGENT has, so no bare column is read out from under a
# GROUP BY that does not contain it. MAX(id) is the group's own aggregate and
# is what the fold in session_tree.py orders by.
_SELECT_MODELS_BY_AGENT = """
SELECT agent_id,
       model,
       MAX(id)
FROM logs
WHERE session_id = ?
  AND agent_id IS NOT NULL AND agent_id <> ''
GROUP BY agent_id, model
ORDER BY MAX(id)
"""

# What each agent in one session is called, and what the session itself is
# called, one row per agent and distinct pair. The panel's fourth query: it
# prints each name beside the id that says the same thing again, and an id
# boxed to four characters is exactly the case a name earns its width in.
#
# No title filter, for the reason _SELECT_MODELS_BY_AGENT gives: agent_name
# describes the agent named in agent_id on every row it appears on, so every
# row of that agent is an answer and a NULL is an answer too.
#
# session_name is grouped rather than aggregated, so no bare column is read
# from under a GROUP BY that does not contain it. Its value is the same on
# every row of a session once the session has a name, and one of two while it
# is being named — which the fold in session_tree.py settles the same way it
# settles two models.
_SELECT_NAMES_BY_AGENT = """
SELECT agent_id,
       agent_name,
       session_name,
       MAX(id)
FROM logs
WHERE session_id = ?
  AND agent_id IS NOT NULL AND agent_id <> ''
GROUP BY agent_id, agent_name, session_name
ORDER BY MAX(id)
"""

# How full each agent's context was when it was last measured. The panel's
# fifth query, and the only one that hands back an answer rather than the
# material for one — see AgentContext for why this fold belongs here and the
# other three belong in session_tree.py.
#
# The inner query is a plain GROUP BY with nothing bare under it: it finds the
# id of each agent's newest measured row and nothing else. The join then reads
# that one row's value. Reading `context_tokens` beside `MAX(id)` in a single
# grouped select would have been shorter and would have leaned on SQLite's own
# rule about bare columns beside a max, which is a rule no other query here
# relies on.
#
# NULLs are excluded rather than ranked. A row that measured nothing is not a
# smaller context, and letting one win would blank a figure that a later poll
# would then bring back — a number blinking in and out of a frame redrawn once
# a second is worse than a number a few rows stale.
_SELECT_CONTEXT_BY_AGENT = """
SELECT logs.agent_id,
       logs.context_tokens,
       logs.id
FROM logs
JOIN (SELECT agent_id, MAX(id) AS last_id
      FROM logs
      WHERE session_id = ?
        AND agent_id IS NOT NULL AND agent_id <> ''
        AND context_tokens IS NOT NULL
      GROUP BY agent_id) newest
  ON logs.agent_id = newest.agent_id AND logs.id = newest.last_id
ORDER BY logs.id
"""

# Which sessions logged anything lately, oldest session first. The panel's
# second source for "has this session been active", and the wider of the two:
# a session appears the moment it logs a row, before it has read a file or
# reached for a skill. Waiting for either of those meant a session that had
# started and was working showed nothing at all.
#
# A row counts when it can say both which session and which agent it came from.
# Neither is a title filter: any event at all is activity, and an agent id is
# what the row has to carry for the tree below it to have somewhere to put it.
# The same agent_id predicate the three per-agent queries above already use,
# and the same session_id one file_read_store applies.
#
# Grouped and filtered exactly the way file_read_store.sessions_active_since
# is, and for the reasons given there — HAVING over the group rather than a
# WHERE over the rows is what keeps ORDER BY MIN(id) from shifting as the
# window slides.
_SELECT_SESSIONS_ACTIVE_SINCE = """
SELECT session_id
FROM logs
WHERE session_id IS NOT NULL AND session_id <> ''
  AND agent_id IS NOT NULL AND agent_id <> ''
GROUP BY session_id
HAVING MAX(logged_at) >= ?
ORDER BY MIN(id)
"""

# Every agent that has logged anything in one session, and the parent each
# claimed. The panel's sixth query, and the one that gets an agent onto the
# tree before it has read a file — the three per-agent queries above say what
# an agent is called and what it ran as, but none of them says where it hangs.
#
# Grouped by the pair, so parent_agent_id is inside the group rather than a
# bare column beside it, which is the same shape _SELECT_MESSAGES_BY_AGENT
# uses and the reason that one could not answer this. An agent that named two
# parents comes back as two rows for session_tree.py to settle, exactly as two
# models or two names do.
_SELECT_AGENTS_BY_SESSION = """
SELECT agent_id,
       parent_agent_id,
       MIN(id),
       MAX(id)
FROM logs
WHERE session_id = ?
  AND agent_id IS NOT NULL AND agent_id <> ''
GROUP BY agent_id, parent_agent_id
ORDER BY MIN(id)
"""


def append(db_path, logged_at, tag, message, session_id=None,
           session_name=None, agent_id=None, agent_name=None,
           parent_agent_id=None, model=None, effort=None, title=None,
           subtitle=None, context_tokens=None):
    """One entry, as a row. Returns whether it was written.

    logged_at, tag and message are the three a row cannot do without. The rest
    are optional and are stored as NULL when absent, because absent is a fact
    the reader renders rather than a gap to fill in here.

    context_tokens is how full the context of the agent in agent_id was when
    the row was written, and NULL is "nothing measured it" rather than a small
    one — the same distinction `file_reads` draws between a NULL estimate and a
    zero. It has no UNKNOWN_ marker beside the others because it is a number:
    there is nothing to write in an integer column that a reader could tell
    from a measurement.
    """
    values = (logged_at, session_id, session_name, agent_id, agent_name,
              parent_agent_id, model, effort, tag, message, title, subtitle,
              context_tokens)
    return sqlite_store.insert(db_path, _INSERT, values, _create_schema)


def read_since(db_path, last_id):
    """Every entry written after last_id, oldest first.

    last_id of 0 reads the whole table. A database that does not exist yet is
    not an error: it is a log nothing has written to, which reads as no rows.
    """
    return sqlite_store.read(db_path, _SELECT_SINCE, (last_id,),
                             _rows_to_entries, [])


def latest_id(db_path):
    """The id of the last entry written, or 0 when there are none.

    Where the tailer starts, so that it prints what happens next rather than
    replaying everything that already has.
    """
    return sqlite_store.read(db_path, _SELECT_LATEST_ID, (),
                             _first_value_or_zero, 0)


def messages_by_agent(db_path, session_id, title):
    """What each agent in one session logged under `title`, per message.

    A list of AgentMessage, ordered by the id of the row each message first
    appeared on — so an agent's skills read in the order it reached for them,
    and a session's agents read in the order they first did.

    Re-aggregated in full on every call, like file_read_store.totals_by_agent
    and for the same reasons: the rows for one session are few, the index
    `logs_by_session` already covers the lookup, and a count recomputed from
    the rows cannot drift from them.

    A database that cannot be read is no rows, which is what every read here
    does: a panel that cannot reach the table draws a session with no skills
    for one second, and then polls again.
    """
    return sqlite_store.read(db_path, _SELECT_MESSAGES_BY_AGENT,
                             (session_id, title), _rows_to_messages, [])


def models_by_agent(db_path, session_id):
    """What each agent in one session logged as running, per distinct value.

    A list of AgentModel, ordered by the id of the last row each value appeared
    on. An agent usually has exactly one, and the list is longer only when its
    rows disagree — a pre-migration NULL followed by a real name, or a spawn
    whose model was not observed until later.

    Deciding between them is session_tree.py's, next to the other rules about
    what an agent's rows claimed; this hands over everything they said.

    Re-read in full on every poll, like the two queries around it and for the
    reasons in notes/features/telemetry/adrs/The panel counts the whole table
    every second.md.
    """
    return sqlite_store.read(db_path, _SELECT_MODELS_BY_AGENT,
                             (session_id,), _rows_to_models, [])


def names_by_agent(db_path, session_id):
    """What each agent in one session is called, per distinct pair of names.

    A list of AgentName, ordered by the id of the last row each pair appeared
    on. An agent usually has exactly one, and the list is longer only when its
    rows disagree — a session named a turn or two in, so its early rows carry
    UNKNOWN_SESSION_NAME and its later ones the title, or a row written before
    either column existed.

    Deciding between them is session_tree.py's, beside the same judgement it
    makes about two models; this hands over everything the rows said.

    Re-read in full on every poll, like the three queries around it and for the
    reasons in notes/features/telemetry/adrs/The panel counts the whole table
    every second.md.
    """
    return sqlite_store.read(db_path, _SELECT_NAMES_BY_AGENT,
                             (session_id,), _rows_to_names, [])


def context_by_agent(db_path, session_id):
    """How full each agent's context was when it was last measured.

    A list of AgentContext, one per agent that has ever been measured, ordered
    by the row each figure was measured on — so the agents read in the order
    they were last heard from. An agent nothing measured is absent rather than
    present with a None, which is what lets the panel print `null` for it
    without having to tell an absent row from a null one.

    Already folded to one row per agent, unlike the three queries above it. The
    reason is in AgentContext: a context size is a measurement rather than a
    claim, so the newest is simply the current one and there is no judgement
    for session_tree.py to make.

    Re-read in full on every poll, like the four queries around it and for the
    reasons in notes/features/telemetry/adrs/The panel counts the whole table
    every second.md.
    """
    return sqlite_store.read(db_path, _SELECT_CONTEXT_BY_AGENT,
                             (session_id,), _rows_to_contexts, [])


def sessions_active_since(db_path, since):
    """The sessions that logged anything at or after `since`, oldest first.

    `since` is an ISO timestamp of the kind logged_at holds. Any row counts, so
    long as it says both which session and which agent it came from: a session
    is on the panel because it is doing something, and there is no one event
    that means "doing something" more than the others do.

    Ordered by the id of each session's first row ever, so the order is stable
    as the window slides — see file_read_store.sessions_active_since, which
    this mirrors in name as well as in shape.
    """
    return sqlite_store.read(db_path, _SELECT_SESSIONS_ACTIVE_SINCE,
                             (since,), _rows_to_session_ids, [])


def agents_by_session(db_path, session_id):
    """Every agent that logged in this session, and the parents each claimed.

    One row per agent and distinct parent, oldest agent first. Unfolded, like
    models_by_agent and names_by_agent: an agent whose early rows carried a
    marker and whose later ones named a real parent has said two things, and
    which one wins is session_tree.py's judgement to make.

    A NULL or empty agent_id is dropped, the same as in the three queries
    beside it: a row that cannot say which agent it came from is one the tree
    has nowhere to hang.
    """
    return sqlite_store.read(db_path, _SELECT_AGENTS_BY_SESSION,
                             (session_id,), _rows_to_agents_seen, [])


def _rows_to_entries(rows):
    return [Entry(*row) for row in rows]


def _rows_to_session_ids(rows):
    return [row[0] for row in rows]


def _rows_to_agents_seen(rows):
    return [AgentSeen(*row) for row in rows]


def _rows_to_messages(rows):
    return [AgentMessage(*row) for row in rows]


def _rows_to_models(rows):
    return [AgentModel(*row) for row in rows]


def _rows_to_names(rows):
    return [AgentName(*row) for row in rows]


def _rows_to_contexts(rows):
    return [AgentContext(*row) for row in rows]


def _first_value_or_zero(rows):
    """MAX(id) over an empty table is a single row holding NULL, not no rows."""
    if not rows or rows[0][0] is None:
        return 0
    return rows[0][0]


def _create_schema(connection):
    """The table, its index, and any column added since this file was made."""
    with connection:
        connection.execute(_CREATE_TABLE)
        connection.execute(_CREATE_INDEX)
        for column in sqlite_store.missing_columns(
                connection, _TABLE_INFO, _LATER_COLUMNS):
            connection.execute(
                _ADD_COLUMN.format(column, _LATER_COLUMNS[column]))
