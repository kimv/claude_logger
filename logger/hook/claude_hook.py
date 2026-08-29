"""Entry point for every Claude Code hook that feeds the logger.

Claude Code runs a hook as a plain subprocess and writes the event to its stdin
as JSON. One script serves every registered hook: it reads that JSON, records
anything the event reveals about which agent spawned which, works out which
ClaudeEvent the event describes, and writes a single log entry for it.

Skills have no event of their own. Claude Code runs one through a tool named
"Skill", so a triggered skill arrives as a PreToolUse event whose tool_name is
that string. A skill Claude picks by itself and one typed as a slash command
both take that same path. Spawning a subagent arrives the same way, through a
tool named "Agent", and is logged from inside the spawner.

The message on a line is the placeholder, except for three. A triggered skill
carries the skill's own name read off the tool call. A spawn carries the model
of the child the Agent call is starting — the one thing on a line that is about
an agent other than the line's own. A permission request carries the tool being
asked about and the one argument worth naming from its input.

PermissionRequest is the only registered event Claude Code fires just for a
person: it runs immediately before the permission prompt is shown, so it fires
only when the call is not already allowed by a rule, a mode or the sandbox.
That is what makes it a request rather than a use, and what leaves "log
permission used, even when pre-approved" open as separate work. It also means
it is unreachable from `claude -p`: a headless session denies with "Permission
prompts are not available in this context" before the hook is consulted, so
this one event has no end to end test — see notes/features/testing/Testing.md.

Each entry carries the event's name as its title, which is what the shape of a
session — opened, opened deeper, finished — is read off later: log_format gives
each title a colour when the row is printed.

Three ids go on every line. session_id holds the same value at every depth: a
subagent shares the session id of the Claude Code window that started it, so it
already links a subagent's lines back to their session and needs no lookup. The
other two, and the lineage the parent comes from, are agent_ids.py.

So do the model and effort, which go on every line too and always describe the
agent named in the agent_id column — the one this hook fired inside, never the
one a spawn is about. They are columns rather than words in a message because
what they answer is a question asked of the table: which model wrote this, and
at what effort. Whatever nothing observed is written as UNKNOWN_MODEL or
UNKNOWN_EFFORT rather than left blank; every reason either can appear is
catalogued in notes/Unknown log values.md.

PostToolUse on the Agent tool is registered but never logged. It exists to
confirm the edge a starting subagent had to claim, so a later line for that
subagent carries the confirmed parent.

Claude Code feeds a hook's stdout back into the model's context, so this script
keeps stdout empty: an entry becomes a row in the log table and nothing else.
Only a failure is printed, because a hook that broke is worth the tokens it
costs to say so.

Nothing here may disrupt a session, so every failure is caught, reported on one
line, and exited from with status 0.
"""

import json
import os
import sys

# logger.py imports time_utils as a top level module, so the directory holding
# the two of them has to be importable before logger itself can be.
_LOGGER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _LOGGER_DIR)

import agent_ids  # noqa: E402
from claude_events import ClaudeEvent  # noqa: E402
from logger import UNKNOWN_EFFORT, UNKNOWN_MODEL  # noqa: E402
from logger import Logger, LogsConfig  # noqa: E402

_EVENT_NAME_FIELD = "hook_event_name"
_SESSION_ID_FIELD = "session_id"
_TOOL_NAME_FIELD = "tool_name"
_TOOL_INPUT_FIELD = "tool_input"
_PRE_TOOL_USE_EVENT = "PreToolUse"
_SKILL_TOOL_NAME = "Skill"
_SKILL_NAME_KEY = "skill"
_MODEL_KEY = "model"
_SUBAGENT_TYPE_KEY = "subagent_type"

# What the message column holds for an event that carries nothing worth saying
# beyond the event itself. Short, because it is on every such line and its whole
# content is "there was no payload here".
_NO_PAYLOAD_MESSAGE = "noPayload"
_FAILURE_PREFIX = "claude-hook logger failed: "

# Written in place of the skill's name when the Skill tool call carries none.
# A named skill is the whole point of the line, so the gap is spelled out rather
# than left to read as an ordinary message.
_UNNAMED_SKILL = "UNKNOWN_SKILL_NAME"

# What a spawn line says about the child being started. UNKNOWN_MODEL and
# UNKNOWN_EFFORT come from logger, which owns what goes in the two columns; the
# same two markers stand in here, so a reader meets one spelling of a gap
# whether it is in a column or in this message.
_SUBAGENT_MESSAGE = "model={} effort={}"

# The one agent type whose model the spawning call cannot name: a fork runs on
# the parent's model, and a model argument on that call is ignored.
_FORK_AGENT_TYPE = "fork"

# What a permission request line says: the tool, then the one argument worth
# naming from its input. A row reading only "Bash" says almost nothing, and the
# whole tool_input is unbounded — a Write carries a file's entire contents — so
# a single field is picked, in this order, and cut to length. The order is by
# how much the field identifies the action: what a Bash call runs, then what a
# file tool touches, then where a fetch goes, then what a search looks for.
_PERMISSION_INPUT_KEYS = ("command", "file_path", "url", "path", "pattern")
_PERMISSION_VALUE_LIMIT = 120
_PERMISSION_ELLIPSIS = "..."
_PERMISSION_MESSAGE = "tool={}"
_PERMISSION_DETAIL = "tool={} {}={}"

# Written in place of the tool's name when the payload carries none. The tool
# is the whole point of the line, the same way a skill's name is, so the gap is
# spelled out rather than left to read as an ordinary message.
_UNNAMED_TOOL = "UNKNOWN_TOOL_NAME"

# Said above the line whose parent came from a spawn claim that had more than
# one possible spawner. The map keeps the same fact as guess: true, and a later
# PostToolUse corrects it there; this line was already written by then.
_AMBIGUOUS_CLAIM_SUBTITLE = "unconfirmed parent — ambiguous spawn claim"

# Claude Code's own event names against what the log file calls them.
_EVENTS_BY_HOOK_NAME = {
    "SessionStart": ClaudeEvent.SESSION_START,
    "SessionEnd": ClaudeEvent.SESSION_END,
    "SubagentStart": ClaudeEvent.SUBAGENT_START,
    "SubagentStop": ClaudeEvent.SUBAGENT_WORK_DONE,
    "Stop": ClaudeEvent.MAIN_AGENT_WORK_DONE,
    "PermissionRequest": ClaudeEvent.PERMISSION_REQUEST,
}

# The tools that get a line of their own, since neither a skill nor a spawn has
# an event of its own. Every other tool is silent, which keeps the hook quiet
# should the matchers in settings.local.json ever be widened.
_EVENTS_BY_TOOL_NAME = {
    _SKILL_TOOL_NAME: ClaudeEvent.SKILL_TRIGGERED,
    agent_ids.SPAWNING_TOOL_NAME: ClaudeEvent.SUBAGENT_SPAWNED,
}


def resolve_event(payload):
    """The ClaudeEvent a payload describes, or None if it describes none.

    A skill and a spawn both come in as PreToolUse events rather than as ones
    of their own, so there the tool name decides. PostToolUse never describes
    an event: it is registered only so the lineage can be confirmed.
    """
    hook_name = payload.get(_EVENT_NAME_FIELD)
    if hook_name == _PRE_TOOL_USE_EVENT:
        return _EVENTS_BY_TOOL_NAME.get(payload.get(_TOOL_NAME_FIELD))
    return _EVENTS_BY_HOOK_NAME.get(hook_name)


def resolve_session_id(payload):
    """The session id, shared by the main thread and every subagent under it."""
    return payload.get(_SESSION_ID_FIELD)


def resolve_message(event, payload):
    """What the line says under its title.

    A triggered skill says the name Claude Code was asked to run, which is the
    skill parameter of the Skill tool call. Both a plugin skill
    ("plugin:skill") and a directory scoped one ("apps/web:deploy") arrive
    spelled the way they were called, and are logged that way.

    A spawn says what the child it is starting will run as. That is the one
    thing a message says about another agent, and it is here rather than in the
    model and effort columns because those describe the agent the line is from,
    which for a spawn is the spawner. A subagent starting or finishing says
    nothing extra: what it runs at is its own line's columns.

    A permission request says which tool is being asked about, and the one
    argument that identifies what it would do.

    Every other event carries the placeholder.
    """
    if event is ClaudeEvent.SKILL_TRIGGERED:
        return _tool_input(payload).get(_SKILL_NAME_KEY) or _UNNAMED_SKILL
    if event is ClaudeEvent.SUBAGENT_SPAWNED:
        return _spawned_message(payload)
    if event is ClaudeEvent.PERMISSION_REQUEST:
        return _permission_message(payload)
    return _NO_PAYLOAD_MESSAGE


def _tool_input(payload):
    """The tool call's arguments, or an empty dict when it carries none."""
    tool_input = payload.get(_TOOL_INPUT_FIELD)
    return tool_input if isinstance(tool_input, dict) else {}


def _spawned_message(payload):
    """model=<model> effort=<level> for the child an Agent call is starting.

    The only thing that has said anything about that child yet is the call
    itself, so the model is the one it asked for — a call that named none is
    answered by Claude Code with the parent's, which is not knowable here and
    reads as UNKNOWN_MODEL. A fork ignores a named model and inherits the
    parent's, so it is not read either.

    Effort is never knowable at a spawn: only the child says what it ran at,
    and it says so on the way out. The spawner's own effort sits on this very
    payload and is deliberately not used — see agent_ids.py.
    """
    tool_input = _tool_input(payload)
    model = None if _is_fork(tool_input) else tool_input.get(_MODEL_KEY)
    return _SUBAGENT_MESSAGE.format(model or UNKNOWN_MODEL, UNKNOWN_EFFORT)


def _is_fork(tool_input):
    return tool_input.get(_SUBAGENT_TYPE_KEY) == _FORK_AGENT_TYPE


def _permission_message(payload):
    """tool=<tool> <key>=<value> for the call a person is being asked about.

    The payload carries the whole tool_input, which is unbounded — a Write
    holds the file it would write — so one identifying field is picked out of
    it rather than the lot. A call whose input names none of them, an MCP tool
    say, is logged as the tool alone, which is still the answer to what was
    asked about.

    Unlike a spawn, everything here describes the very call being asked about,
    not another agent: the request and the line are the same event.
    """
    tool_name = payload.get(_TOOL_NAME_FIELD) or _UNNAMED_TOOL
    tool_input = _tool_input(payload)
    for key in _PERMISSION_INPUT_KEYS:
        value = tool_input.get(key)
        if isinstance(value, str) and value:
            return _PERMISSION_DETAIL.format(
                tool_name, key, _one_line(value))
    return _PERMISSION_MESSAGE.format(tool_name)


def _one_line(value):
    """A value collapsed to one line and cut to length.

    A row is one line in log_tail.py's output, so a multi-line command must not
    become several; and a value long enough to bury the fields printed beside
    it is cut rather than wrapped.
    """
    collapsed = " ".join(value.split())
    if len(collapsed) <= _PERMISSION_VALUE_LIMIT:
        return collapsed
    return collapsed[:_PERMISSION_VALUE_LIMIT] + _PERMISSION_ELLIPSIS


def log_event(event, payload, config, ambiguous_parent=False):
    """One row: the event name as its title, over the event's own message.

    The model and effort columns are resolved for the agent this hook fired
    inside, on every event rather than only on the subagent ones, and either
    that nothing observed is written as its marker rather than left blank.

    The colour that title is read in is not decided here. The table stores no
    formatting, so log_format picks a colour off the title when the row is
    printed — which is also why a session opening, a subagent opening under it
    and work finishing still read apart in a terminal.
    """
    details = agent_ids.resolve_details(payload, config.lineage_root_path)
    Logger(config).log(
        message=resolve_message(event, payload),
        sessionId=resolve_session_id(payload),
        agentId=agent_ids.resolve_agent_id(payload),
        parentAgentId=agent_ids.resolve_parent_agent_id(
            payload, config.lineage_root_path),
        model=details.model or UNKNOWN_MODEL,
        effort=details.effort or UNKNOWN_EFFORT,
        title=event.value,
        subtitle=_AMBIGUOUS_CLAIM_SUBTITLE if ambiguous_parent else None,
    )


def handle(payload, config=None):
    """One payload, start to finish. Returns the event logged, or None.

    The lineage is recorded first so that the line about to be written can use
    it: a subagent's own SubagentStart is what claims its spawn, and without
    that order the start line would still be the one line that cannot name a
    parent. Taking the config as an argument is what lets a test drive this
    without a subprocess or a real log root.
    """
    if config is None:
        config = LogsConfig()
    ambiguous_parent = agent_ids.observe(payload, config.lineage_root_path)
    event = resolve_event(payload)
    if event is None:
        return None
    log_event(event, payload, config, ambiguous_parent)
    return event


def main():
    try:
        handle(json.load(sys.stdin))
    except Exception as error:
        print("{}{}".format(_FAILURE_PREFIX, error))
    sys.exit(0)


if __name__ == "__main__":
    main()
