"""How a row from the log table is printed.

The table holds facts and no formatting, so everything about what a log entry
looks like is here: the colours, the three line layout, the `+++ subtitle +++`
marker, and what stands in for a value the table records as NULL or as one of
its unknown-value markers.

Every entry prints as three lines, in this order:

    <time>[ <title>]
    <agent id>/<agent name> | <session id>/<session name> | <parent agent id>
        | <model>/<effort>
    <tag> -> <message>

The id line is positional: the fields always appear in that order, so they are
printed bare rather than each behind an `id=` style prefix. A title, when the
entry has one, joins the time on that first line; nothing separates it from
the entry before or after, so the log stays as dense as the ids line under it.
A subtitle, when present, prints as its own `+++ text +++` line between the
time(+title) line and the ids line.

The bare `/` inside a field means "that is": what is on the right says what is
on the left again, in the form a person reads rather than the one a query joins
on. An id keeps its name beside it that way, instead of the two ending up at
opposite ends of the line.

The agent id and parent agent id are boxed to exactly four characters, so
those two columns line up the same way on every row: the last four characters
of whatever the table holds, since that is the part that still tells two ids
apart once the shared prefix a generator gives them is cut away. The main
agent marker is the one id-shaped value with no useful tail of its own — it
reads the same however you slice it — so it gets a fixed short form, `agt0`,
instead. A NULL parent already prints as the four-character `null`, so it is
untouched. The session id prints in full instead: a session is looked up by
its whole id (see `file_read_tail.py`), so a truncated form would not be
something you could paste back anywhere.

The two names are cut to _NAME_LIMIT rather than boxed. A name is written by a
person or by a model, so its length is not something the log can rely on the
way it relies on an id's, and the id line is the width the whole entry sits in
— the message under it is cut to fit inside that same width. What survives is
the front, which is the part that tells one session apart from the next.

Short names stand in for the long markers the table stores. UNKNOWN_MODEL
prints as `nullModel`, PARENT_CLAIM_NOT_FOUND as `noMatch`, and so on — see
_SHORT_NAMES. The stored spelling is unchanged: these are values in columns and
log_store owns them, while how long they read in a log line is this file's
call. The four levels in log_levels shorten the same way, to their first
letter, because a tag is on every line and the default `INFO` carries no
information when it is.

A message is cut to _MESSAGE_LIMIT characters. What goes in the column is
unbounded — a read line names the file it read, a permission line the command
it was asked about — and the log is scanned down the left rather than read
across, so a message long enough to wrap costs more than the tail of it is
worth. The stored message keeps its full length; only the printed one is cut,
which is why whoever writes a message puts the identifying part first.

Main Agent Work Done shares Subagent Work Done's grey: both mark a turn
finishing, one level apart, and depth already reads off the agent id column.

Every line a row prints is also indented by that same depth: none for the main
agent, one level for a direct subagent, two for a subagent of a subagent.
Depth is read from parent_agent_id alone, the same column the colour above
reads — see _depth.

The colour a title takes is decided here rather than by whoever wrote the
entry, because it is a property of how the log reads and not of the event. It
is looked up by the title itself: the titles are the ClaudeEvent values, and an
event this map says nothing about falls back to its row's level — a DEBUG row
in light blue, so the reads and searches recede from the events around them —
and then to the terminal's own colour. The title map wins over the level,
because an event given a colour of its own was given it for a reason.

Colour is written straight into the printed line as an ANSI escape, so `tail`
and `less -R` show it. Nothing coloured is ever stored — that was the point of
moving to a table.
"""

from datetime import datetime

import time_utils
from claude_events import ClaudeEvent
from log_levels import LogLevel
from log_store import (MAIN_AGENT_ID, PARENT_CLAIM_CONTRADICTED,
                       PARENT_CLAIM_NOT_FOUND, UNKNOWN_AGENT_NAME,
                       UNKNOWN_EFFORT, UNKNOWN_MODEL, UNKNOWN_PARENT_AGENT_ID,
                       UNKNOWN_SESSION_NAME, UNRESOLVED_PARENT_MARKERS)

_SUBTITLE_PREFIX = "+++ "
_SUBTITLE_SUFFIX = " +++"
_FIELD_SEPARATOR = " | "
# Inside a field, between two renderings of one thing: an id and its name, or
# a model and the effort it ran at. No spaces around it, so the pair reads as
# one field against the spaced `|` between fields.
_PAIR_SEPARATOR = "/"
_MESSAGE_SEPARATOR = " -> "

# The longest a message prints as, ellipsis included, so that the tag/message
# line stays inside the width the two lines above it already sit in. Anything
# longer is cut rather than wrapped — see the module docstring.
_MESSAGE_LIMIT = 50
_MESSAGE_ELLIPSIS = "..."

# One level of nesting, applied per depth: a direct child of the main agent
# once, a grandchild twice. Depth reads off parent_agent_id alone — a row never
# needs its neighbours to know how deep it is: no parent is the main agent
# itself, the main agent's own id as parent is a direct child, and anything
# else is at least a grandchild.
_INDENT_UNIT = "    "

# What is printed in place of a NULL. A session id and an agent id are supposed
# to be there, so their absence is an error and reads as one — in red, below;
# a parent may legitimately be absent, so it reads as a quiet null. These are
# boxed to four characters the same way a real id is — see last4 — so an
# error id is exactly as wide as the one it replaces.
MISSING_SESSION_ID = "noSession"
MISSING_AGENT_ID = "noAgent"
MISSING_PARENT_AGENT_ID = "null"

# The main agent's parent slot names it with a marker rather than a real id
# (see log_store.MAIN_AGENT_ID), so there is no generated tail to box down to
# four characters the way last4 does everywhere else — the marker reads the
# same however you slice it. It gets a fixed short form instead.
MAIN_AGENT_ID_SHORT = "agt0"

# A model and an effort read the same way as a parent. A NULL is a caller that
# said nothing about them at all — a hand written entry, or a row from before
# the columns existed — rather than a session event whose model went
# unobserved, which is one of the markers below.
MISSING_MODEL = "null"
MISSING_EFFORT = "null"

# A name reads as a quiet null the same way. For session_name that is a row no
# session event wrote — a hand written entry, or one from before the column
# existed. For agent_name it is that too, and also the ordinary main thread,
# which has no name to print: nothing in Claude Code gives one to a session not
# started with `--agent`.
MISSING_SESSION_NAME = "null"
MISSING_AGENT_NAME = "null"

# How much of a name prints. Both are written by people or by a model — a
# session title is a sentence and an agent name is up to 64 characters — and
# the id line is the width the whole entry sits in, so a name is cut the way a
# message is rather than allowed to set that width. The front survives, because
# that is the part that tells two sessions apart.
_NAME_LIMIT = 20
_NAME_ELLIPSIS = "…"

# UNRESOLVED_PARENT_MARKERS, UNKNOWN_MODEL and UNKNOWN_EFFORT are stored values
# rather than renderings, so they are log_store's to define; all are printed in
# red here so a gap never reads as an answer — an unresolved parent as a root
# agent that simply has no parent, an unobserved effort as none.
#
# They are also printed short. A stored marker is written to be unmistakable in
# a column of a database, which makes it far longer than the id or model name
# it stands next to in a log line, and the id line is now positional rather
# than labelled, so a long marker is the widest thing on it. The short form
# names the same gap in the same camelCase shape as the fields around it. Only
# the rendering changes: log_store keeps the stored spelling, and a marker
# missing from this map prints exactly as stored.
_SHORT_NAMES = {
    UNKNOWN_PARENT_AGENT_ID: "nullParent",
    PARENT_CLAIM_NOT_FOUND: "noMatch",
    PARENT_CLAIM_CONTRADICTED: "contradicted",
    UNKNOWN_MODEL: "nullModel",
    UNKNOWN_EFFORT: "nullEffort",
    UNKNOWN_SESSION_NAME: "unnamed",
    UNKNOWN_AGENT_NAME: "unnamed",
}

# Tags shortened the same way. A tag is on every line, and INFO — the default
# from logs.config — says nothing when it is there; a single letter keeps the
# column without spending the width. The four are log_levels' scale, so the map
# is built from it rather than spelled out again here, and a tag from outside
# that scale prints exactly as stored.
_SHORT_TAGS = {level.value: level.value[0] for level in LogLevel}

# 256 colour codes: 9 is the terminal theme's bright red, 244 a mid grey that
# stays readable on light and dark backgrounds, 94 a dark brown, 10 the theme's
# bright green, 28 a green dark enough to read as a step down from it, 16 a
# true black, 11 the theme's bright yellow, 208 an orange that sits between
# that yellow and the red without being mistaken for either, and 117 a light
# blue — pale enough to recede, which is what the debug lines want.
_ANSI_RESET = "\033[0m"
RED = "\033[38;5;9m"
GRAY = "\033[38;5;244m"
DARK_BROWN = "\033[38;5;94m"
GREEN = "\033[38;5;10m"
DARK_GREEN = "\033[38;5;28m"
BLACK = "\033[38;5;16m"
YELLOW = "\033[38;5;11m"
ORANGE = "\033[38;5;208m"
LIGHT_BLUE = "\033[38;5;117m"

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

# The colour a row takes from its level alone, for a title TITLE_COLORS says
# nothing about. Only DEBUG is here: it is the one level that exists to be told
# apart from everything else at a glance — a file read is in the log because the
# harness could record it, not because anyone asked — and INFO is the default,
# so colouring it would colour almost every line. WARN and ERROR are left to the
# titles that carry them; a guardrail violation is already red.
LEVEL_COLORS = {
    LogLevel.DEBUG.value: LIGHT_BLUE,
}


def paint(text, color):
    """Wrap text in an ANSI colour, closing it again with a reset."""
    return "{}{}{}".format(color, text, _ANSI_RESET)


def title_color(title, tag=None):
    """The colour this title's line takes, or None for no colour.

    The title decides first, because an event given a colour of its own was
    given it to be found by. Only then does the row's level get a say, which is
    what paints a debug line light blue without any event having to ask.
    """
    return TITLE_COLORS.get(title) or LEVEL_COLORS.get(tag)


def format_entry(entry):
    """One row as the lines it prints: time(+title), ids, tag and message."""
    lines = []
    lines.extend(
        format_time_and_title(entry.logged_at, entry.title, entry.tag))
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
    """The id line: agent, session and parent, each with what it is called.

    <agent id>/<agent name> | <session id>/<session name> | <parent id>
        | <model>/<effort>

    These describe the agent named in agent_id — see
    [[Model and effort as columns]] — so they sit together on their own line,
    one level below the time and title. The fields are unlabelled: they are
    always these four in this order, so a prefix on each repeats on every line
    of the log to say what position already says. The `|` separators between
    fields are dark brown.

    A bare `/` joins the pairs inside a field, with no spaces around it. It
    means the same thing all three times it appears: the thing on the right
    says the thing on the left again, in a form a person reads rather than one
    a query joins on. So an id keeps its name beside it instead of the two
    drifting to opposite ends of the line — see
    [[Session and agent names as columns]].

    Each NULL prints as its own marker — see the constants above. The agent id
    and parent agent id are boxed to exactly four characters — see last4 — the
    session id prints in full, the two names are cut to _NAME_LIMIT, and model
    and effort are not boxed at all, since they read as words rather than ids.
    """
    agent = _pair(_agent_id(entry.agent_id), _agent_name(entry.agent_name))
    session = _pair(_session_id(entry.session_id),
                    _session_name(entry.session_name))
    model_and_effort = _pair(_model(entry.model), _effort(entry.effort))
    return _separator().join([
        agent,
        session,
        _parent_agent_id(entry.parent_agent_id),
        model_and_effort,
    ])


def format_tag_message(entry):
    """The tag, then the message: <tag> -> <message>.

    The tag is shortened where _SHORT_TAGS has a form for it; anything else
    prints as it was stored. The message is cut to _MESSAGE_LIMIT.
    """
    return "{}{}{}".format(_tag(entry.tag), _arrow(), _message(entry.message))


def format_time_and_title(logged_at, title, tag=None):
    """The time alone, or the time and title on one line.

    With no title this is just the printed time. With a title, the time and
    title share one line — "<time> <title>". Nothing else marks it off: no
    blank line above and no rule below, so entries run straight into each
    other and the log stays as dense as the ids line under them. A colour,
    from the title or failing that from the row's level, paints that line.
    """
    time = format_time(logged_at)
    if title is None:
        return [time]
    text = "{} {}".format(time, title)
    color = title_color(title, tag)
    if color is None:
        return [text]
    return [paint(text, color)]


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


def last4(id_str):
    """The last four characters of an id, so every id box is the same width.

    The last four rather than the first: a generator's ids typically share a
    prefix, so the tail is the part that still tells two of them apart at a
    glance.

    Public, unlike the rest of the helpers here, because
    session_panel_format.py boxes its ids the same way and this is the rule
    saying how. How an id is shown is one of the decisions this module owns; a
    second copy of the rule in a second module is how the two come to disagree.
    """
    return id_str[-4:]


def _session_id(session_id):
    if session_id is None:
        return paint(MISSING_SESSION_ID, RED)
    return session_id


def _agent_id(agent_id):
    if agent_id is None:
        return paint(last4(MISSING_AGENT_ID), RED)
    if agent_id == MAIN_AGENT_ID:
        return MAIN_AGENT_ID_SHORT
    return last4(agent_id)


def _parent_agent_id(parent_agent_id):
    if parent_agent_id is None:
        return paint(MISSING_PARENT_AGENT_ID, GRAY)
    if parent_agent_id == MAIN_AGENT_ID:
        return MAIN_AGENT_ID_SHORT
    if parent_agent_id in UNRESOLVED_PARENT_MARKERS:
        return paint(last4(_short(parent_agent_id)), RED)
    return last4(parent_agent_id)


def _session_name(session_name):
    if session_name is None:
        return paint(MISSING_SESSION_NAME, GRAY)
    if session_name == UNKNOWN_SESSION_NAME:
        return paint(_short(UNKNOWN_SESSION_NAME), RED)
    return _cut_name(session_name)


def _agent_name(agent_name):
    if agent_name is None:
        return paint(MISSING_AGENT_NAME, GRAY)
    if agent_name == UNKNOWN_AGENT_NAME:
        return paint(_short(UNKNOWN_AGENT_NAME), RED)
    return _cut_name(agent_name)


def _cut_name(name):
    """A name at most _NAME_LIMIT characters, ellipsis included.

    Cut from the end for the same reason a message is: the front of a session
    title or an agent name is the part that tells it apart from the next one.
    A single character ellipsis, rather than the message's three dots, because
    the budget here is a fifth of the size and three of it would be spent
    saying that something was cut.
    """
    if len(name) <= _NAME_LIMIT:
        return name
    return name[:_NAME_LIMIT - len(_NAME_ELLIPSIS)] + _NAME_ELLIPSIS


def _model(model):
    if model is None:
        return paint(MISSING_MODEL, GRAY)
    if model == UNKNOWN_MODEL:
        return paint(_short(UNKNOWN_MODEL), RED)
    return model


def _effort(effort):
    if effort is None:
        return paint(MISSING_EFFORT, GRAY)
    if effort == UNKNOWN_EFFORT:
        return paint(_short(UNKNOWN_EFFORT), RED)
    return effort


def _tag(tag):
    return _SHORT_TAGS.get(tag, tag)


def _message(message):
    """The message, cut to _MESSAGE_LIMIT characters, ellipsis included.

    Cut from the end, so what survives is the front of the message. That is
    where a writer puts what identifies the line — the tool, then its output
    size, then the unbounded path or command that made it long in the first
    place — so the part lost is the part a reader can go and look up.
    """
    if message is None or len(message) <= _MESSAGE_LIMIT:
        return message
    return message[:_MESSAGE_LIMIT - len(_MESSAGE_ELLIPSIS)] + _MESSAGE_ELLIPSIS


def _short(stored_value):
    """The short form of a stored marker, or the marker itself if it has none."""
    return _SHORT_NAMES.get(stored_value, stored_value)


def _pair(value, said_again):
    """Two renderings of one thing, joined by the `/` that means "that is"."""
    return "{}{}{}".format(value, _pair_separator(), said_again)


def _separator():
    return paint(_FIELD_SEPARATOR, DARK_BROWN)


def _pair_separator():
    return paint(_PAIR_SEPARATOR, DARK_BROWN)


def _arrow():
    return paint(_MESSAGE_SEPARATOR, DARK_BROWN)
