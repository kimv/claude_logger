"""The Claude Code events this hook logs, named as the log file spells them.

Each value is the human readable name handed to the title parameter of
Logger.log, which renders it as a dashed banner above the message line.

All five trigger points are listed, but only SESSION_START and SKILL_TRIGGERED
are registered in v1. The other three are hookable today, since Claude Code
already emits SubagentStart, SubagentStop and PermissionRequest events carrying
the data they need, so they are kept here for the future version to register
rather than redefine.
"""

from enum import Enum


class ClaudeEvent(Enum):
    SESSION_START = "Session Start"
    SKILL_TRIGGERED = "Skill Triggered"
    SUBAGENT_START = "Subagent Start"
    SUBAGENT_WORK_DONE = "Subagent Work Done"
    PERMISSION_REQUEST = "Permission Request"
