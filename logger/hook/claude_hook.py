"""Entry point for every Claude Code hook that feeds the logger.

Claude Code runs a hook as a plain subprocess and writes the event to its stdin
as JSON. One script serves every registered hook: it reads that JSON, records
anything the event reveals about which agent spawned which, works out which
ClaudeEvent the event describes, and writes a single log entry for it.

Skills have no event of their own, and reach this hook by two different roads.
A skill Claude picks for itself is run through a tool named "Skill", so it
arrives as a PreToolUse event whose tool_name is that string. A skill Kim types
as a slash command never becomes a tool call at all — Claude Code expands it
and hands the body to the model — so the only event that mentions it is
UserPromptSubmit, and the name has to be read out of the prompt. Which slash
commands count, and why a built-in like /clear must not, is skill_command.py.
Spawning a subagent arrives the first way, through a tool named "Agent", and is
logged from inside the spawner.

A file read is the same again, through Read, Grep or Glob — every call to any
of those three is a read, so the tool name alone decides. Bash is the odd one:
most of what runs through it changes something rather than reading it, so it
is logged as a read only when its command looks like one (see
file_read.is_read_like_bash). Every read, direct or indirect, is logged from
inside the agent that made the call, which is what lets it be traced back to
that agent without a header of its own — the three ids on the very next line
already name it.

A read is logged on the way out, from PostToolUse, and not on the way in. That
is the one event carrying `tool_response`, and how much came back is the thing
worth knowing about a read: a Grep over the vault and a Grep that matched
nothing cost the same on the way in and nothing like the same on the way out.
It also means a call that was denied, or that failed, writes no line — nothing
was read — where a PreToolUse line would have claimed one.

A read is also the one event that writes two rows rather than one. The `logs`
row below is its place in the shape of the session; a second row goes to the
`file_reads` table, naming the file and estimating what it cost to read — see
file_read.py. They are apart because they answer apart: the log narrates a
session, and that table measures one.

The message on a line is the placeholder, except for four. A triggered skill
carries the skill's own name, read off the tool call or out of the typed
prompt, whichever of the two started it. A spawn carries the model
of the child the Agent call is starting — the one thing on a line that is about
an agent other than the line's own. A permission request and a file read both
carry the tool involved and the one argument worth naming from its input —
which file, which pattern, which command — and a read carries the size of what
came back between the two.

A read is also the one event tagged below the default: DEBUG rather than INFO,
because it is in the log because the harness could record it rather than
because anyone asked for it, and there are more of them than of everything else
put together. log_tail's --level is what that buys, and log_format paints a
debug line light blue. See log_levels.py for the scale.

PermissionRequest is the only registered event Claude Code fires just for a
person: it runs immediately before the permission prompt is shown, so it fires
only when the call is not already allowed by a rule, a mode or the sandbox.
That is what makes it a request rather than a use, and what leaves "log
permission used, even when pre-approved" open as separate work. It also means
it is unreachable from `claude -p`: a headless session denies with "Permission
prompts are not available in this context" before the hook is consulted, so
this one event has no end to end test — see notes/features/testing/testing.md.

Each entry carries the event's name as its title, which is what the shape of a
session — opened, opened deeper, finished — is read off later: log_format gives
each title a colour when the row is printed.

Three ids go on every line. session_id holds the same value at every depth: a
subagent shares the session id of the Claude Code window that started it, so it
already links a subagent's lines back to their session and needs no lookup. The
other two, and the lineage the parent comes from, are agent_ids.py.

Two of those three ids also go on the line in words: session_name, which is
what a person calls this session, and agent_name, which is what Claude Code
calls the agent in agent_id. Both come from agent_ids.py as well, out of the
transcript and the lineage map, since no payload can be relied on for either —
see notes/features/hook/adrs/namesNotOnPayload.md.

So do the model and effort, which go on every line too and always describe the
agent named in the agent_id column — the one this hook fired inside, never the
one a spawn is about. They are columns rather than words in a message because
what they answer is a question asked of the table: which model wrote this, and
at what effort. Whatever nothing observed is written as UNKNOWN_MODEL or
UNKNOWN_EFFORT rather than left blank; every reason either can appear is
catalogued in notes/unknownLogValues.md.

Every line also says how full the context of the agent in `agent_id` was when
it was written. That is the one number the harness records rather than
estimates, and it comes out of the same transcript the model and the names
already do — transcript.py, which the hook is handed the path to and the panel
is not. Which transcript is read depends on which agent fired: the main
thread's turns are in the session's own file, and a subagent's are in a file
beside it that has to be derived. An agent nothing has measured yet stores
NULL, which is the ordinary state of a session's first line and of every
subagent Claude Code starts internally.

PostToolUse on the Agent tool is registered but never logged. It exists to
confirm the edge a starting subagent had to claim, so a later line for that
subagent carries the confirmed parent. Every other PostToolUse this hook is
registered for is a read.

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
import file_read  # noqa: E402
import skill_command  # noqa: E402
import transcript  # noqa: E402
from claude_events import ClaudeEvent  # noqa: E402
from log_levels import LogLevel  # noqa: E402
from log_values import MAIN_AGENT_ID  # noqa: E402
from log_values import UNKNOWN_AGENT_NAME, UNKNOWN_SESSION_NAME  # noqa: E402
from log_values import UNKNOWN_EFFORT, UNKNOWN_MODEL  # noqa: E402
from logger import Logger  # noqa: E402
from logs_config import LogsConfig  # noqa: E402

_EVENT_NAME_FIELD = "hook_event_name"
_SESSION_ID_FIELD = "session_id"
_TOOL_NAME_FIELD = "tool_name"
_TOOL_INPUT_FIELD = "tool_input"
_TOOL_RESPONSE_FIELD = "tool_response"
_PROMPT_FIELD = "prompt"
_CWD_FIELD = "cwd"
_TRANSCRIPT_PATH_FIELD = "transcript_path"
_PRE_TOOL_USE_EVENT = "PreToolUse"
_POST_TOOL_USE_EVENT = "PostToolUse"
_USER_PROMPT_SUBMIT_EVENT = "UserPromptSubmit"
_SKILL_TOOL_NAME = "Skill"
_SKILL_NAME_KEY = "skill"
_MODEL_KEY = "model"
_SUBAGENT_TYPE_KEY = "subagent_type"

# The tool a file is read through indirectly. Unlike Read, Grep and Glob, a
# Bash call is not a read by itself — most of what runs through it changes
# something rather than reading it — so it is asked about rather than given a
# straight entry in _EVENTS_BY_TOOL_NAME. What counts as a read-like command,
# and which file it read, are both file_read.py's: they are the same knowledge
# at two depths.
_BASH_TOOL_NAME = "Bash"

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
# UNKNOWN_EFFORT come from log_values, which owns what goes in the two columns; the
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
_PERMISSION_TOOL = "tool={}"
_PERMISSION_DETAIL = "{}={}"

# How much came back from a read, said in the fewest characters that still
# answer "was that a lot?": whole bytes under a kilobyte, one decimal above it.
# It sits directly after the tool name and before the file or pattern, because
# log_format cuts a message to 50 characters from the end and an unbounded path
# would otherwise push the size off the line.
_OUTPUT_SIZE = "out={}"
_SIZE_UNITS = (("MB", 1024 * 1024), ("kB", 1024))
_BYTES = "{}B"
_SCALED_BYTES = "{:.1f}{}"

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

# The tools that get a line of their own on the way in, since neither a skill
# nor a spawn has an event of its own. Every other tool is silent there, which
# keeps the hook quiet should the matchers in settings.json ever be
# widened.
_EVENTS_BY_TOOL_NAME = {
    _SKILL_TOOL_NAME: ClaudeEvent.SKILL_TRIGGERED,
    agent_ids.SPAWNING_TOOL_NAME: ClaudeEvent.SUBAGENT_SPAWNED,
}

# The tools whose every call is a read, recognised on the way out. Bash is not
# among them because most of what runs through it is not a read — see
# _resolve_read_event.
_READ_TOOL_NAMES = frozenset({"Read", "Grep", "Glob"})

# The level a read is logged at, against the INFO every other event takes from
# logs.config. See the module docstring, and log_levels.py for the scale.
_TAGS_BY_EVENT = {
    ClaudeEvent.FILE_READ: LogLevel.DEBUG.value,
}


def resolve_event(payload):
    """The ClaudeEvent a payload describes, or None if it describes none.

    A skill and a spawn come in as PreToolUse events rather than as ones of
    their own, so there the tool name decides. A read is a PostToolUse event
    instead — that is the only one carrying what came back — and the tool name
    decides there too, except for Bash, which is a read or not depending on the
    command it was called with. PostToolUse on the Agent tool still describes
    nothing: it is registered only so the lineage can be confirmed.

    UserPromptSubmit fires for every prompt Kim sends and describes almost none
    of them. It is registered for the one case that has no other event at all:
    a skill invoked by typing its slash command, which never becomes a tool
    call. Every other prompt — a sentence, a built-in command like /clear — is
    left unlogged, the same as any tool this hook does not recognise.
    """
    hook_name = payload.get(_EVENT_NAME_FIELD)
    if hook_name == _PRE_TOOL_USE_EVENT:
        return _EVENTS_BY_TOOL_NAME.get(payload.get(_TOOL_NAME_FIELD))
    if hook_name == _POST_TOOL_USE_EVENT:
        return _resolve_read_event(payload)
    if hook_name == _USER_PROMPT_SUBMIT_EVENT:
        return _resolve_typed_skill_event(payload)
    return _EVENTS_BY_HOOK_NAME.get(hook_name)


def _resolve_read_event(payload):
    """FILE_READ when the finished call read something, None otherwise.

    A Bash call carrying none of file_read's read-like words is left unlogged
    rather than guessed at, the same as any other tool this hook does not
    recognise.
    """
    tool_name = payload.get(_TOOL_NAME_FIELD)
    if tool_name in _READ_TOOL_NAMES:
        return ClaudeEvent.FILE_READ
    if (tool_name == _BASH_TOOL_NAME
            and file_read.is_read_like_bash(_tool_input(payload))):
        return ClaudeEvent.FILE_READ
    return None


def _resolve_typed_skill_event(payload):
    """SKILL_TRIGGERED when the prompt is a skill's slash command, None otherwise.

    A prompt naming no skill is silence rather than a guess: skill_command
    holds the whole of that judgement, and the reason it is deliberately narrow.
    """
    if _typed_skill_name(payload) is None:
        return None
    return ClaudeEvent.SKILL_TRIGGERED


def _typed_skill_name(payload):
    """The skill a typed prompt invokes, spelled as typed, or None.

    The project directory comes off the payload rather than from this file's
    own location: a session running in a worktree invokes that worktree's
    skills, and CLAUDE_PROJECT_DIR would point at the checkout the hook was
    configured from.
    """
    return skill_command.resolve(payload.get(_PROMPT_FIELD),
                                 payload.get(_CWD_FIELD))


def resolve_tag(event):
    """The level this event is logged at, or None to take logs.config's default.

    Only a read has one of its own; everything else is INFO, which is what the
    default already is, so it is left unsaid rather than repeated on every call.
    """
    return _TAGS_BY_EVENT.get(event)


def resolve_session_id(payload):
    """The session id, shared by the main thread and every subagent under it."""
    return payload.get(_SESSION_ID_FIELD)


def resolve_message(event, payload):
    """What the line says under its title.

    A triggered skill says the name Claude Code was asked to run: the skill
    parameter of the Skill tool call when the model reached for it, and the
    first word of the prompt when Kim typed its slash command. Both a plugin
    skill ("plugin:skill") and a directory scoped one ("apps/web:deploy")
    arrive spelled the way they were called, either road, and are logged that
    way.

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
        return _skill_message(payload)
    if event is ClaudeEvent.SUBAGENT_SPAWNED:
        return _spawned_message(payload)
    if event in (ClaudeEvent.PERMISSION_REQUEST, ClaudeEvent.FILE_READ):
        return _identifying_call_message(payload)
    return _NO_PAYLOAD_MESSAGE


def _skill_message(payload):
    """The name of the skill that was run, whichever road it came in by.

    A typed slash command has already been matched against a SKILL.md by the
    time this is reached, so there is a name there; the tool call is the one
    that can arrive naming nothing, and UNKNOWN_SKILL_NAME is for that.
    """
    if payload.get(_EVENT_NAME_FIELD) == _USER_PROMPT_SUBMIT_EVENT:
        return _typed_skill_name(payload)
    return _tool_input(payload).get(_SKILL_NAME_KEY) or _UNNAMED_SKILL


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
    """tool=<tool>[ out=<size>][ <key>=<value>] for the call this line is about.

    Shared by two events: a permission request, about the call a person is
    being asked about, and a file read, about the call that read something,
    direct or indirect. Both need the same thing said — which tool, and what
    it touched — so one function says it for both.

    The size sits between the two and appears only when the payload carries a
    response, which is what separates the two events in practice: a read is
    logged once its call has come back, a permission request before its call
    has run. Its place in the line is deliberate — log_format cuts a message to
    50 characters from the end, so anything that must survive goes before the
    unbounded path or command.

    The payload carries the whole tool_input, which is unbounded — a Write
    holds the file it would write — so one identifying field is picked out of
    it rather than the lot. A call whose input names none of them, an MCP tool
    say, is logged without one, which still answers what was asked about or
    read.

    Unlike a spawn, everything here describes the very call the line is about,
    not another agent: the call and the line are the same event.
    """
    parts = [_PERMISSION_TOOL.format(
        payload.get(_TOOL_NAME_FIELD) or _UNNAMED_TOOL)]
    size = _output_size(payload)
    if size is not None:
        parts.append(_OUTPUT_SIZE.format(_human_size(size)))
    detail = _identifying_input(payload)
    if detail is not None:
        parts.append(detail)
    return " ".join(parts)


def _identifying_input(payload):
    """<key>=<value> for the first input field that says what the call touched.

    The keys are tried in _PERMISSION_INPUT_KEYS order, which is by how much
    each identifies the action. None when the input names none of them.
    """
    tool_input = _tool_input(payload)
    for key in _PERMISSION_INPUT_KEYS:
        value = tool_input.get(key)
        if isinstance(value, str) and value:
            return _PERMISSION_DETAIL.format(key, _one_line(value))
    return None


def _output_size(payload):
    """How many bytes the finished call handed back, or None if it has not.

    Only a PostToolUse payload carries a response at all, so None here is what
    tells a read apart from a permission request. The response is whatever the
    tool returned — a string for some tools, a structure for others — so it is
    measured as the JSON it arrived as rather than reached into: the question
    is how much came back, not what was in it.
    """
    response = payload.get(_TOOL_RESPONSE_FIELD)
    if response is None:
        return None
    if isinstance(response, str):
        text = response
    else:
        try:
            text = json.dumps(response)
        except Exception:
            text = str(response)
    return len(text.encode("utf-8", "replace"))


def _human_size(size):
    """A byte count as the shortest thing that still answers "was that a lot?"."""
    for suffix, unit in _SIZE_UNITS:
        if size >= unit:
            return _SCALED_BYTES.format(size / unit, suffix)
    return _BYTES.format(size)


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

    The two name columns are resolved the same way and marked the same way,
    with one exception: an agent with no name is only a gap when it is a
    subagent, since every subagent has at least an agent type to be called by.
    The main thread of an ordinary session has no name for the same reason a
    root agent has no parent, so it is stored as NULL and reads as a quiet
    null rather than as something that went unobserved.

    The tag is the event's own level where it has one — only a read does — and
    otherwise the default from logs.config, which the logger fills in when this
    passes None.

    The colour that title is read in is not decided here. The table stores no
    formatting, so log_format picks a colour off the title when the row is
    printed — which is also why a session opening, a subagent opening under it
    and work finishing still read apart in a terminal.
    """
    details = agent_ids.resolve_details(payload, config.lineage_root_path)
    agent_id = agent_ids.resolve_agent_id(payload)
    Logger(config).log(
        message=resolve_message(event, payload),
        sessionId=resolve_session_id(payload),
        sessionName=agent_ids.resolve_session_name(payload)
        or UNKNOWN_SESSION_NAME,
        agentId=agent_id,
        agentName=details.name or _nameless_agent(agent_id),
        parentAgentId=agent_ids.resolve_parent_agent_id(
            payload, config.lineage_root_path),
        model=details.model or UNKNOWN_MODEL,
        effort=details.effort or UNKNOWN_EFFORT,
        tag=resolve_tag(event),
        title=event.value,
        subtitle=_AMBIGUOUS_CLAIM_SUBTITLE if ambiguous_parent else None,
        contextTokens=resolve_context_tokens(payload, agent_id),
    )


def resolve_context_tokens(payload, agent_id):
    """How full this agent's context was when it last spoke, or None.

    Which file answers is decided by which agent this hook fired inside, the
    same split resolve_details makes for the model and the name. The payload's
    `transcript_path` names the session's transcript at every depth, so it is
    the answer for the main thread and only the starting point for a subagent,
    whose own turns are written elsewhere.

    None means nothing has measured this agent yet. That covers the first line
    of a session, whose turn is not on disk when the hook fires, and every
    agent Claude Code starts internally, which has no transcript at all — see
    notes/features/agentIds/acceptanceCriteria/parentAgentIdCriteria.md for that
    population. It is stored as NULL rather than a marker
    because the column is an integer and there is no number a reader could tell
    from a measurement.
    """
    transcript_path = payload.get(_TRANSCRIPT_PATH_FIELD)
    if agent_id == MAIN_AGENT_ID:
        return transcript.resolve_context(transcript_path)
    return transcript.resolve_subagent_context(transcript_path, agent_id)


def _nameless_agent(agent_id):
    """What agent_name holds when nothing named the agent: NULL, or the marker.

    The main thread of an ordinary session is nameless as a fact rather than as
    a gap — nothing in Claude Code gives it a name unless the session was
    started with `--agent` — so it stores NULL, which log_format prints as a
    quiet null. A subagent always has at least an agent type on its own
    payload, so reaching here means the payload said neither, which is a gap
    and is named as one.
    """
    return None if agent_id == MAIN_AGENT_ID else UNKNOWN_AGENT_NAME


def handle(payload, config=None):
    """One payload, start to finish. Returns the event logged, or None.

    The lineage is recorded first so that the line about to be written can use
    it: a subagent's own SubagentStart is what claims its spawn, and without
    that order the start line would still be the one line that cannot name a
    parent. Taking the config as an argument is what lets a test drive this
    without a subprocess or a real log root.

    A read writes a second row after its log line, into `file_reads`. It comes
    after rather than before because the log row is the one a session cannot do
    without: if measuring the read fails, the line about it is already written.
    """
    if config is None:
        config = LogsConfig()
    ambiguous_parent = agent_ids.observe(payload, config.lineage_root_path)
    event = resolve_event(payload)
    if event is None:
        return None
    log_event(event, payload, config, ambiguous_parent)
    if event is ClaudeEvent.FILE_READ:
        file_read.record(payload, config)
    return event


def main():
    try:
        handle(json.load(sys.stdin))
    except Exception as error:
        print("{}{}".format(_FAILURE_PREFIX, error))
    sys.exit(0)


if __name__ == "__main__":
    main()
