"""Entry point for every Claude Code hook that feeds the logger.

Claude Code runs a hook as a plain subprocess and writes the event to its stdin
as JSON. One script serves every registered hook: it reads that JSON, works out
which ClaudeEvent the event describes, and writes a single log entry for it.

Skills have no event of their own. Claude Code runs one through a tool named
"Skill", so a triggered skill arrives as a PreToolUse event whose tool_name is
that string. A skill Claude picks by itself and one typed as a slash command
both take that same path.

Only the session id is logged as the agent id. Claude Code fills in agent_id
solely when a hook fires inside a subagent and omits it on the main thread, so
SessionStart could never carry one and the real agent id goes unrecorded in v1.
Reading it is left to the future version that adds the subagent events, whose
payloads do carry it.

Logger.log prints as well as writes, and Claude Code feeds the stdout of a
SessionStart hook back into the model's context, so these lines also land in the
session itself. That is intended.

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

from claude_events import ClaudeEvent  # noqa: E402
from logger import Logger, LogsConfig  # noqa: E402

_EVENT_NAME_FIELD = "hook_event_name"
_SESSION_ID_FIELD = "session_id"
_TOOL_NAME_FIELD = "tool_name"
_TOOL_USE_EVENT_NAME = "PreToolUse"
_SKILL_TOOL_NAME = "Skill"
_TODO_MESSAGE = "TODO message goes here"
_FAILURE_PREFIX = "claude-hook logger failed: "

# Claude Code's own event names against what the log file calls them. The three
# commented out lines are the future version: those events exist and already
# carry their data, they are just not registered in settings.local.json yet.
_EVENTS_BY_HOOK_NAME = {
    "SessionStart": ClaudeEvent.SESSION_START,
    # "SubagentStart": ClaudeEvent.SUBAGENT_START,
    # "SubagentStop": ClaudeEvent.SUBAGENT_WORK_DONE,
    # "PermissionRequest": ClaudeEvent.PERMISSION_REQUEST,
}


def resolve_event(payload):
    """The ClaudeEvent a payload describes, or None if it describes none.

    A skill comes in as a PreToolUse event rather than one of its own, so the
    tool name decides. Checking it keeps the hook quiet about every other tool
    should the matcher in settings.local.json ever be widened.
    """
    hook_name = payload.get(_EVENT_NAME_FIELD)
    if hook_name == _TOOL_USE_EVENT_NAME:
        if payload.get(_TOOL_NAME_FIELD) == _SKILL_TOOL_NAME:
            return ClaudeEvent.SKILL_TRIGGERED
        return None
    return _EVENTS_BY_HOOK_NAME.get(hook_name)


def resolve_agent_id(payload):
    """The session id, standing in for the agent id it is logged as.

    See the module docstring: agent_id reaches a hook only inside a subagent,
    so the events logged in v1 would leave the field empty. The session id is
    always present, which keeps every line attributable to a session.
    """
    return payload.get(_SESSION_ID_FIELD)


def log_event(event, agent_id):
    """One entry: the event name as a title, over the placeholder message.

    parentAgentId stays None, which the logger writes as a grey null, until the
    future version starts reading the parent out of the subagent events.
    """
    Logger(LogsConfig()).log(
        message=_TODO_MESSAGE,
        agentId=agent_id,
        parentAgentId=None,
        title=event.value,
        subtitle=None,
    )


def main():
    try:
        payload = json.load(sys.stdin)
        event = resolve_event(payload)
        if event is not None:
            log_event(event, resolve_agent_id(payload))
    except Exception as error:
        print("{}{}".format(_FAILURE_PREFIX, error))
    sys.exit(0)


if __name__ == "__main__":
    main()
