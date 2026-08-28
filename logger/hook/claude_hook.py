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

The message on a line is the placeholder, except for a triggered skill, which
carries the skill's own name read off the tool call, and for the three subagent
lines, which carry the model and effort of the subagent they are about. A spawn
reads them off the Agent call it is watching; a start and a stop read them back
out of the lineage map, since neither is in those payloads — see agent_ids.py.
Effort is not knowable until an agent has finished, so both a spawn and a start
read UNKNOWN_EFFORT; by the time it stops, its own stop payload has said what
it ran at.

The title above the line is painted in the colour claude_events gives that
event, so the shape of a session — opened, opened deeper, finished — is legible
before the line itself is read.

Three ids go on every line. session_id holds the same value at every depth: a
subagent shares the session id of the Claude Code window that started it, so it
already links a subagent's lines back to their session and needs no lookup. The
other two, and the lineage the parent comes from, are agent_ids.py.

PostToolUse on the Agent tool is registered but never logged. It exists to
confirm the edge a starting subagent had to claim, so a later line for that
subagent carries the confirmed parent.

Claude Code feeds a hook's stdout back into the model's context, so this script
keeps stdout empty: the logger is asked not to echo, and a log line goes to the
file alone. Only a failure is printed, because a hook that broke is worth the
tokens it costs to say so.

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
import claude_events  # noqa: E402
from claude_events import ClaudeEvent  # noqa: E402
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

_TODO_MESSAGE = "TODO message goes here"
_FAILURE_PREFIX = "claude-hook logger failed: "

# Written in place of the skill's name when the Skill tool call carries none.
# A named skill is the whole point of the line, so the gap is spelled out rather
# than left to read as an ordinary message.
_UNNAMED_SKILL = "UNKNOWN_SKILL_NAME"

# Written in place of the model or the effort a starting subagent runs at when
# nothing observed it: a call that named no model and whose tool result has not
# landed yet, or a model that takes no effort parameter. Spelled out for the
# same reason as the skill above — a blank would read as a value.
_UNKNOWN_MODEL = "UNKNOWN_MODEL"
_UNKNOWN_EFFORT = "UNKNOWN_EFFORT"
_SUBAGENT_MESSAGE = "model={} effort={}"

# The one agent type whose model the spawning call cannot name: a fork runs on
# the parent's model, and a model argument on that call is ignored.
_FORK_AGENT_TYPE = "fork"

# The two events whose line says what the subagent the hook fired inside runs
# at, read back out of the lineage map. SUBAGENT_SPAWNED is not one of them: it
# fires inside the spawner, so the lineage would answer with the spawner's own
# model and effort rather than with the child's.
_SUBAGENT_EVENTS = (ClaudeEvent.SUBAGENT_START, ClaudeEvent.SUBAGENT_WORK_DONE)

# Said above the line whose parent came from a spawn claim that had more than
# one possible spawner. The map keeps the same fact as guess: true, and a later
# PostToolUse corrects it there; this line was already written by then.
_AMBIGUOUS_CLAIM_SUBTITLE = "unconfirmed parent — ambiguous spawn claim"

# Claude Code's own event names against what the log file calls them.
# PermissionRequest stays commented out: the event exists, but its payload has
# never been seen here, so registering it would log a shape nothing has checked.
_EVENTS_BY_HOOK_NAME = {
    "SessionStart": ClaudeEvent.SESSION_START,
    "SubagentStart": ClaudeEvent.SUBAGENT_START,
    "SubagentStop": ClaudeEvent.SUBAGENT_WORK_DONE,
    # "PermissionRequest": ClaudeEvent.PERMISSION_REQUEST,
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


def resolve_message(event, payload, lineage_root_path=None):
    """What the line says under its title.

    A triggered skill says the name Claude Code was asked to run, which is the
    skill parameter of the Skill tool call. Both a plugin skill
    ("plugin:skill") and a directory scoped one ("apps/web:deploy") arrive
    spelled the way they were called, and are logged that way.

    A subagent starting or finishing says the model and effort it runs at, and
    so does a spawn — about the child being spawned, not about the spawner the
    hook fired inside. Every other event still carries the placeholder.
    """
    if event is ClaudeEvent.SKILL_TRIGGERED:
        return _tool_input(payload).get(_SKILL_NAME_KEY) or _UNNAMED_SKILL
    if event is ClaudeEvent.SUBAGENT_SPAWNED:
        return _spawned_message(payload)
    if event in _SUBAGENT_EVENTS:
        return _subagent_message(payload, lineage_root_path)
    return _TODO_MESSAGE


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
    return _SUBAGENT_MESSAGE.format(model or _UNKNOWN_MODEL, _UNKNOWN_EFFORT)


def _is_fork(tool_input):
    return tool_input.get(_SUBAGENT_TYPE_KEY) == _FORK_AGENT_TYPE


def _subagent_message(payload, lineage_root_path):
    """model=<model> effort=<level>, with a marker for either one unobserved.

    Neither is in the payload. Both come from the lineage map, and what
    agent_ids.observe recorded a moment ago is what makes them readable here —
    the spawn claim on the way in, the agent's own effort on the way out. A
    starting subagent has no effort recorded yet, so its line says so.
    """
    details = agent_ids.resolve_spawn_details(payload, lineage_root_path)
    model = getattr(details, "model", None)
    effort = getattr(details, "effort", None)
    return _SUBAGENT_MESSAGE.format(model or _UNKNOWN_MODEL,
                                    effort or _UNKNOWN_EFFORT)


def log_event(event, payload, config, ambiguous_parent=False):
    """One entry: the event name as a title, over the event's own message.

    The title is painted in the colour claude_events gives that event, so a
    session opening, a subagent opening under it and work finishing are told
    apart before a word of the line is read.

    echo=False because this process's stdout is the model's context, not a
    terminal someone is watching.
    """
    Logger(config, echo=False).log(
        message=resolve_message(event, payload, config.lineage_root_path),
        sessionId=resolve_session_id(payload),
        agentId=agent_ids.resolve_agent_id(payload),
        parentAgentId=agent_ids.resolve_parent_agent_id(
            payload, config.lineage_root_path),
        title=event.value,
        titleColor=claude_events.title_color(event),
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
