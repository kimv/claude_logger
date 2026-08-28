"""The Claude Code events this harness logs, named as the log spells them.

Each value is the human readable name handed to the title parameter of
Logger.log, stored in the title column, and rendered as a dashed banner above
the message line. What colour that banner takes is log_format.py's decision,
looked up by the title: the table stores no formatting, so nothing about how an
event appears can live here any more.

Seven of these are registered to the logging hook: SESSION_START, SESSION_END,
SKILL_TRIGGERED, SUBAGENT_SPAWNED, SUBAGENT_START, SUBAGENT_WORK_DONE and
MAIN_AGENT_WORK_DONE. PERMISSION_REQUEST is not. Claude Code does emit a
PermissionRequest event, but its payload has never been observed here, so it is
kept defined and left unregistered rather than logged on an unchecked shape.

MAIN_AGENT_WORK_DONE is the main thread's own turn finishing, off Claude Code's
Stop event — the same moment SUBAGENT_WORK_DONE marks for a subagent, one level
up.

SESSION_END closes what SESSION_START opened, and is the one event Claude Code
gives a deadline: every SessionEnd hook in the settings shares a 1.5 second
budget, so what runs there has to be a single row and nothing more.

GUARDRAIL_VIOLATION is the odd one out: it names no Claude Code event at all,
and is written by the guardrail hook (guardrail/guardrail_hook.py) when
something Kim owns went missing from the vault. It lives here because this is
where the log's titles are decided, and a reader of the log meets it alongside
the rest.

SUBAGENT_SPAWNED is logged from inside the agent doing the spawning, at the
moment it calls the Agent tool, so the line's own agent id is the spawner's and
its parent is the spawner's parent. The child it starts gets its own
SUBAGENT_START line once it exists.

This module sits in logger/ rather than in logger/hook/ because log_format.py
needs these titles to key its colours by, and the guardrail hook names one from
outside the hook package too. It is not a hook concern alone.
"""

from enum import Enum


class ClaudeEvent(Enum):
    SESSION_START = "Session Start"
    SKILL_TRIGGERED = "Skill Triggered"
    SUBAGENT_SPAWNED = "Subagent Spawned"
    SUBAGENT_START = "Subagent Start"
    SUBAGENT_WORK_DONE = "Subagent Work Done"
    MAIN_AGENT_WORK_DONE = "Main Agent Work Done"
    SESSION_END = "Session End"
    PERMISSION_REQUEST = "Permission Request"
    GUARDRAIL_VIOLATION = "Guardrail Violation"
