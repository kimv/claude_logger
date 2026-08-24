"""The Claude Code events this hook logs, named as the log file spells them.

Each value is the human readable name handed to the title parameter of
Logger.log, which renders it as a dashed banner above the message line.

Five of the six are registered: SESSION_START, SKILL_TRIGGERED,
SUBAGENT_SPAWNED, SUBAGENT_START and SUBAGENT_WORK_DONE. PERMISSION_REQUEST is
the one that is not. Claude Code does emit a PermissionRequest event, but its
payload has never been observed here, so it is kept defined and left
unregistered rather than logged on an unchecked shape.

SUBAGENT_SPAWNED is logged from inside the agent doing the spawning, at the
moment it calls the Agent tool, so the line's own agent id is the spawner's and
its parent is the spawner's parent. The child it starts gets its own
SUBAGENT_START line once it exists.
"""

from enum import Enum


class ClaudeEvent(Enum):
    SESSION_START = "Session Start"
    SKILL_TRIGGERED = "Skill Triggered"
    SUBAGENT_SPAWNED = "Subagent Spawned"
    SUBAGENT_START = "Subagent Start"
    SUBAGENT_WORK_DONE = "Subagent Work Done"
    PERMISSION_REQUEST = "Permission Request"
