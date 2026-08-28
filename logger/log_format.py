"""How a row from the log table is printed.

The table holds facts and no formatting, so everything about what a log entry
looks like is here: the colours, the three line layout, the dashed title
banner, the `+++ subtitle +++` marker, and what stands in for a value the table
records as NULL.

Every entry prints as three lines, in this order:

    <time>[ <title>]
    id=<agent id> | session=<session id> | parent=<parent agent id> |
    model=<model> | effort=<effort>
    <tag> -> <message>

A title, when the entry has one, joins the time on that first line, and the
whole line is wrapped in a blank line above and a rule of dashes both above and
below — the banner. The dashes are measured against the time+title text before
the colour is applied, so an escape code never widens them. A subtitle, when
present, prints as its own `+++ text +++` line between the banner (or the bare
time line, if there is no title) and the ids line.

Main Agent Work Done shares Subagent Work Done's grey: both mark a turn
finishing, one level apart, and depth already reads off the agent id column.

Every line a row prints is also indented by that same depth: none for the main
agent, one level for a direct subagent, two for a subagent of a subagent.
Depth is read from parent_agent_id alone, the same column the colour above
reads — see _depth.

The colour a title takes is decided here rather than by whoever wrote the
entry, because it is a property of how the log reads and not of the event. It
is looked up by the title itself: the titles are the ClaudeEvent values, and an
event this map says nothing about is printed in the terminal's own colour.

Colour is written straight into the printed line as an ANSI escape, so `tail`
and `less -R` show it. Nothing coloured is ever stored — that was the point of
moving to a table.
"""

from datetime import datetime

import time_utils
from claude_events import ClaudeEvent
from log_store import (MAIN_AGENT_ID, UNKNOWN_EFFORT, UNKNOWN_MODEL,
                       UNRESOLVED_PARENT_MARKERS)

_SUBTITLE_PREFIX = "+++ "
_SUBTITLE_SUFFIX = " +++"
_FIELD_SEPARATOR = " | "
_MESSAGE_SEPARATOR = " -> "

# One level of nesting, applied per depth: a direct child of the main agent
# once, a grandchild twice. Depth reads off parent_agent_id alone — a row never
# needs its neighbours to know how deep it is: no parent is the main agent
# itself, the main agent's own id as parent is a direct child, and anything
# else is at least a grandchild.
_INDENT_UNIT = "    "

# What is printed in place of a NULL. A session id and an agent id are supposed
# to be there, so their absence is an error and reads as one; a parent may
# legitimately be absent, so it reads as a quiet null.
MISSING_SESSION_ID = "ERROR_MISSING_SESSION_ID"
MISSING_AGENT_ID = "ERROR_MISSING_AGENT_ID"
MISSING_PARENT_AGENT_ID = "null"

# A model and an effort read the same way as a parent. A NULL is a caller that
# said nothing about them at all — a hand written entry, or a row from before
# the columns existed — rather than a session event whose model went
# unobserved, which is the marker below.
MISSING_MODEL = "null"
MISSING_EFFORT = "null"

# UNRESOLVED_PARENT_MARKERS, UNKNOWN_MODEL and UNKNOWN_EFFORT are stored values
# rather than renderings, so they are log_store's to define; all are printed in
# red here so a gap never reads as an answer — an unresolved parent as a root
# agent that simply has no parent, an unobserved effort as none.

# 256 colour codes: 9 is the terminal theme's bright red, 244 a mid grey that
# stays readable on light and dark backgrounds, 94 a dark brown, 10 the theme's
# bright green, 28 a green dark enough to read as a step down from it, 16 a
# true black, 11 the theme's bright yellow, and 208 an orange that sits between
# that yellow and the red without being mistaken for either.
_ANSI_RESET = "\033[0m"
RED = "\033[38;5;9m"
GRAY = "\033[38;5;244m"
DARK_BROWN = "\033[38;5;94m"
GREEN = "\033[38;5;10m"
DARK_GREEN = "\033[38;5;28m"
BLACK = "\033[38;5;16m"
YELLOW = "\033[38;5;11m"
ORANGE = "\033[38;5;208m"

# The colour each title banner is painted in, keyed by the title as it is
# written to the table. A session opening is green and a subagent opening under
# it a darker green, so depth reads off the colour; work finishing is grey, so
# a scroll of the log shows the openings first, and a session ending is black,
# the far end of that scale. A guardrail violation is red, the one thing in the
# log that wants finding. A skill invocation is yellow, so it stands out from
# the openings and closings around it. A permission request is orange: it is
# the one event that stopped to wait for a person, which is worth spotting
# without reading as a fault the way red does. A title missing from this map is
# printed in the terminal's own colour, which is what the one event standing in
# for a tool call gets: a spawn punctuates a session rather than bounding it.
TITLE_COLORS = {
    ClaudeEvent.SESSION_START.value: GREEN,
    ClaudeEvent.SUBAGENT_START.value: DARK_GREEN,
    ClaudeEvent.SUBAGENT_WORK_DONE.value: GRAY,
    ClaudeEvent.MAIN_AGENT_WORK_DONE.value: GRAY,
    ClaudeEvent.SESSION_END.value: BLACK,
    ClaudeEvent.GUARDRAIL_VIOLATION.value: RED,
    ClaudeEvent.SKILL_TRIGGERED.value: YELLOW,
    ClaudeEvent.PERMISSION_REQUEST.value: ORANGE,
}


def paint(text, color):
    """Wrap text in an ANSI colour, closing it again with a reset."""
    return "{}{}{}".format(color, text, _ANSI_RESET)


def title_color(title):
    """The colour this title's banner takes, or None for no colour."""
    return TITLE_COLORS.get(title)


def format_entry(entry):
    """One row as the lines it prints: time(+title), ids, tag and message."""
    lines = []
    lines.extend(format_time_and_title(entry.logged_at, entry.title))
    if entry.subtitle is not None:
        lines.append(format_subtitle(entry.subtitle))
    lines.append(format_ids(entry))
    lines.append(format_tag_message(entry))
    return _indent(lines, _depth(entry.parent_agent_id))


def _depth(parent_agent_id):
    """How many agents spawned this one, capped at two: root, child, grandchild.

    Read off parent_agent_id alone, since that already says which case a row
    is in without needing to see the rest of the table. An unresolved marker
    counts as a direct child rather than a grandchild: per
    notes/Unknown log values.md, its most common cause by far is a subagent
    Claude Code started internally, which never emitted a PreToolUse spawn for
    any hook to see — "the expected, permanent case" for an ordinary child, not
    a sign of extra depth. Only an actual agent id as the parent — this row's
    own spawner naming itself, confirmed by a claim or a tool result — means a
    subagent spawned this one, which is what makes it a grandchild.
    """
    if parent_agent_id is None:
        return 0
    if (parent_agent_id == MAIN_AGENT_ID
            or parent_agent_id in UNRESOLVED_PARENT_MARKERS):
        return 1
    return 2


def _indent(lines, entry_depth):
    """Every non-blank line prefixed by depth; a blank line stays blank."""
    prefix = _INDENT_UNIT * entry_depth
    return [prefix + line if line else line for line in lines]


def format_ids(entry):
    """The id line: agent, session and parent ids, then model and effort.

    id=<agent id> | session=<session id> | parent=<parent id> | model=<model>
    | effort=<effort>

    These describe the agent named in agent_id — see
    [[Model and effort as columns]] — so they sit together on their own line,
    one level below the time and title. The separators are dark brown; each
    NULL prints as its own marker — see the constants above.
    """
    fields = [
        "id=" + _agent_id(entry.agent_id),
        "session=" + _session_id(entry.session_id),
        "parent=" + _parent_agent_id(entry.parent_agent_id),
        "model=" + _model(entry.model),
        "effort=" + _effort(entry.effort),
    ]
    return _separator().join(fields)


def format_tag_message(entry):
    """The tag, then the message: <tag> -> <message>."""
    return "{}{}{}".format(entry.tag, _arrow(), entry.message)


def format_time_and_title(logged_at, title):
    """The time alone, or the time and title banked behind a dashed banner.

    With no title this is just the printed time. With a title, the time and
    title share one line — "<time> <title>" — wrapped in a blank line above
    and a rule of dashes both above and below, sized to that combined text so
    an escape code never widens them. A colour, when the title has one, paints
    the whole banner so it reads as one block.
    """
    time = format_time(logged_at)
    if title is None:
        return [time]
    text = "{} {}".format(time, title)
    color = title_color(title)
    dashes = "-" * len(text)
    if color is None:
        return ["", dashes, text, dashes]
    return ["", paint(dashes, color), paint(text, color), paint(dashes, color)]


def format_subtitle(subtitle):
    return "{}{}{}".format(_SUBTITLE_PREFIX, subtitle, _SUBTITLE_SUFFIX)


def format_time(logged_at):
    """The stored ISO timestamp as ddMMMYY-hh:mm:ss:ms.

    The table stores ISO because that sorts and parses; the log has always read
    in the project's own format, so it still does. A timestamp that will not
    parse is printed as it was stored rather than dropped — an odd looking time
    is more use than a line that never appears.
    """
    try:
        return time_utils.current_time_pretty(datetime.fromisoformat(logged_at))
    except Exception:
        return logged_at


def _session_id(session_id):
    if session_id is None:
        return paint(MISSING_SESSION_ID, RED)
    return session_id


def _agent_id(agent_id):
    if agent_id is None:
        return paint(MISSING_AGENT_ID, RED)
    return agent_id


def _parent_agent_id(parent_agent_id):
    if parent_agent_id is None:
        return paint(MISSING_PARENT_AGENT_ID, GRAY)
    if parent_agent_id in UNRESOLVED_PARENT_MARKERS:
        return paint(parent_agent_id, RED)
    return parent_agent_id


def _model(model):
    if model is None:
        return paint(MISSING_MODEL, GRAY)
    if model == UNKNOWN_MODEL:
        return paint(UNKNOWN_MODEL, RED)
    return model


def _effort(effort):
    if effort is None:
        return paint(MISSING_EFFORT, GRAY)
    if effort == UNKNOWN_EFFORT:
        return paint(UNKNOWN_EFFORT, RED)
    return effort


def _separator():
    return paint(_FIELD_SEPARATOR, DARK_BROWN)


def _arrow():
    return paint(_MESSAGE_SEPARATOR, DARK_BROWN)
