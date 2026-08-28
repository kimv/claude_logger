"""The Claude Code events this hook logs, named and coloured as the log spells
them.

Each value is the human readable name handed to the title parameter of
Logger.log, which renders it as a dashed banner above the message line.
TITLE_COLORS says what colour that banner takes, so the two facts about how an
event appears in the log sit together, next to each other.

Five of these are registered to the logging hook: SESSION_START,
SKILL_TRIGGERED, SUBAGENT_SPAWNED, SUBAGENT_START and SUBAGENT_WORK_DONE.
PERMISSION_REQUEST is not. Claude Code does emit a PermissionRequest event, but
its payload has never been observed here, so it is kept defined and left
unregistered rather than logged on an unchecked shape.

GUARDRAIL_VIOLATION is the odd one out: it names no Claude Code event at all,
and is written by the guardrail hook (guardrail/guardrail_hook.py) when
something Kim owns went missing from the vault. It lives here because this is
where the log's titles and their colours are decided, and a reader of the log
meets it alongside the rest.

SUBAGENT_SPAWNED is logged from inside the agent doing the spawning, at the
moment it calls the Agent tool, so the line's own agent id is the spawner's and
its parent is the spawner's parent. The child it starts gets its own
SUBAGENT_START line once it exists.
"""

from enum import Enum

import logger


class ClaudeEvent(Enum):
    SESSION_START = "Session Start"
    SKILL_TRIGGERED = "Skill Triggered"
    SUBAGENT_SPAWNED = "Subagent Spawned"
    SUBAGENT_START = "Subagent Start"
    SUBAGENT_WORK_DONE = "Subagent Work Done"
    PERMISSION_REQUEST = "Permission Request"
    GUARDRAIL_VIOLATION = "Guardrail Violation"


# The colour each title banner is painted in. A session opening is green and a
# subagent opening under it a darker green, so depth reads off the colour; work
# finishing is grey, so a scroll of a log shows the openings first. A guardrail
# violation is red, the one thing in the log that wants finding. An event
# missing from this map is titled in the terminal's own colour, which is what
# the two that stand in for tool calls get: they punctuate a session rather
# than bound it.
TITLE_COLORS = {
    ClaudeEvent.SESSION_START: logger.GREEN,
    ClaudeEvent.SUBAGENT_START: logger.DARK_GREEN,
    ClaudeEvent.SUBAGENT_WORK_DONE: logger.GRAY,
    ClaudeEvent.GUARDRAIL_VIOLATION: logger.RED,
}


def title_color(event):
    """The colour this event's title banner takes, or None for no colour."""
    return TITLE_COLORS.get(event)
