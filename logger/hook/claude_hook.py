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

A file read is the same again, through Read, Grep or Glob — every call to any
of those three is a read, so the tool name alone decides. Bash is the odd one:
most of what runs through it changes something rather than reading it, so it
is logged as a read only when its command looks like one (see
_is_read_like_bash). Every read, direct or indirect, is logged from inside the
agent that made the call, which is what lets it be traced back to that agent
without a header of its own — the three ids on the very next line already
name it.

The message on a line is the placeholder, except for four. A triggered skill
carries the skill's own name read off the tool call. A spawn carries the model
of the child the Agent call is starting — the one thing on a line that is about
an agent other than the line's own. A permission request and a file read both
carry the tool involved and the one argument worth naming from its input —
which file, which pattern, which command.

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
import re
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

# The tool a file is read through indirectly, and the field its call carries
# the shell command in. Unlike Read, Grep and Glob, a Bash call is not a read
# by itself — most of what runs through it changes something rather than
# reading it — so it needs its own command in mind of _resolve_bash_event
# rather than a straight entry in _EVENTS_BY_TOOL_NAME.
_BASH_TOOL_NAME = "Bash"
_COMMAND_KEY = "command"

# The first word of a Bash command that identifies it as a read rather than a
# write: cat, grep and their kin print a file's contents without changing it,
# which is the same thing Read, Grep and Glob do directly. This is a
# heuristic, not a parse of the shell — a command with side effects earlier in
# a pipeline (`rm x; cat y`) still reads y and is still logged, and a read
# hidden inside another program (`python3 script.py`) is invisible to it, the
# same way it would be invisible to a person skimming the command. It is
# deliberately narrow: mislabelling a write as a read would be worse than
# missing a read this cannot see.
_READ_LIKE_BASH_COMMANDS = frozenset({
    "cat", "head", "tail", "less", "more", "grep", "egrep", "fgrep", "rg",
    "ag", "sed", "awk", "wc", "strings", "xxd", "hexdump", "od", "file",
})
_COMMAND_TOKEN_SPLIT = re.compile(r"[\s|;&]+")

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
# an event of its own. Read, Grep and Glob join them here because every call to
# any of the three is a read; Bash is not in this map because most of what runs
# through it is not — see _resolve_bash_event. Every other tool is silent,
# which keeps the hook quiet should the matchers in settings.local.json ever be
# widened.
_EVENTS_BY_TOOL_NAME = {
    _SKILL_TOOL_NAME: ClaudeEvent.SKILL_TRIGGERED,
    agent_ids.SPAWNING_TOOL_NAME: ClaudeEvent.SUBAGENT_SPAWNED,
    "Read": ClaudeEvent.FILE_READ,
    "Grep": ClaudeEvent.FILE_READ,
    "Glob": ClaudeEvent.FILE_READ,
}


def resolve_event(payload):
    """The ClaudeEvent a payload describes, or None if it describes none.

    A skill, a spawn and a direct read all come in as PreToolUse events rather
    than as ones of their own, so there the tool name decides. Bash is the one
    tool name that decides nothing by itself: whether it counts as a read
    depends on the command it was called with. PostToolUse never describes an
    event: it is registered only so the lineage can be confirmed.
    """
    hook_name = payload.get(_EVENT_NAME_FIELD)
    if hook_name != _PRE_TOOL_USE_EVENT:
        return _EVENTS_BY_HOOK_NAME.get(hook_name)
    tool_name = payload.get(_TOOL_NAME_FIELD)
    if tool_name == _BASH_TOOL_NAME:
        return _resolve_bash_event(payload)
    return _EVENTS_BY_TOOL_NAME.get(tool_name)


def _resolve_bash_event(payload):
    """FILE_READ when the command looks like a read, None otherwise.

    A command carrying none of the tokens in _READ_LIKE_BASH_COMMANDS is left
    unlogged rather than guessed at, the same as any other tool this hook does
    not recognise.
    """
    if _is_read_like_bash(_tool_input(payload)):
        return ClaudeEvent.FILE_READ
    return None


def _is_read_like_bash(tool_input):
    command = tool_input.get(_COMMAND_KEY)
    if not isinstance(command, str):
        return False
    tokens = _COMMAND_TOKEN_SPLIT.split(command)
    return any(token in _READ_LIKE_BASH_COMMANDS for token in tokens if token)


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
    if event in (ClaudeEvent.PERMISSION_REQUEST, ClaudeEvent.FILE_READ):
        return _identifying_call_message(payload)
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


def _identifying_call_message(payload):
    """tool=<tool> <key>=<value> for the call this line is about.

    Shared by two events: a permission request, about the call a person is
    being asked about, and a file read, about the call that read something,
    direct or indirect. Both need the same thing said — which tool, and what
    it touched — so one function says it for both.

    The payload carries the whole tool_input, which is unbounded — a Write
    holds the file it would write — so one identifying field is picked out of
    it rather than the lot. A call whose input names none of them, an MCP tool
    say, is logged as the tool alone, which is still the answer to what was
    asked about or read.

    Unlike a spawn, everything here describes the very call the line is about,
    not another agent: the call and the line are the same event.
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
