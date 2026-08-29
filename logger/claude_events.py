"""The Claude Code events this harness logs, named as the log spells them.

Each value is the human readable name handed to the title parameter of
Logger.log, stored in the title column, and rendered as a dashed banner above
the message line. What colour that banner takes is log_format.py's decision,
looked up by the title: the table stores no formatting, so nothing about how an
event appears can live here any more.

Nine of these are registered to the logging hook: SESSION_START, SESSION_END,
SKILL_TRIGGERED, SUBAGENT_SPAWNED, SUBAGENT_START, SUBAGENT_WORK_DONE,
MAIN_AGENT_WORK_DONE, PERMISSION_REQUEST and FILE_READ.

FILE_READ is logged from inside whichever agent made the read, direct or
indirect: Claude Code's own Read tool, a Grep or Glob search, or a Bash call
whose command looks like it read a file rather than changed one. It carries
the same agent_id, session_id and parent_agent_id as every other line, which
is what lets a read be traced back to the specific agent — main thread or a
subagent at any depth — that made it, without a header of its own. It is
written from PostToolUse, once the call has come back, so the line can say how
much came back with it.

It is also the one event logged at DEBUG rather than the INFO default: there
are more reads than everything else put together, and none of them was asked
for. See log_levels.py for the scale that makes them skippable.

PERMISSION_REQUEST is the one event that fires for a person rather than for the
model: Claude Code runs it immediately before showing a permission prompt, so
it marks a call that no rule, mode or sandbox already allowed. That is what
makes it a request and not a use — logging every permission a session relies
on, pre-approved ones included, is separate work and is still open in
notes/TODO.md. The same fact makes it unreachable from a headless `claude -p`
run, which denies before consulting the hook, so it is the one registered event
with no end to end test.

MAIN_AGENT_WORK_DONE is the main thread's own turn finishing, off Claude Code's
Stop event — the same moment SUBAGENT_WORK_DONE marks for a subagent, one level
up.

SESSION_END closes what SESSION_START opened, and is the one event Claude Code
gives a deadline: every SessionEnd hook in the settings shares a 1.5 second
budget, so what runs there has to be a single row and nothing more.

GUARDRAIL_VIOLATION is the odd one out: it names no Claude Code event at all,
and is written by the guardrail hook (guardrail/commit_guard_hook.py) when the
notes integrity check failed and a git command was refused. It carries two
levels rather than one — WARN for the refusal, ERROR for the second failure in
a row, which stops the session. It lives here because this is where the log's
titles are decided, and a reader of the log meets it alongside the rest.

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
    FILE_READ = "File Read"
    GUARDRAIL_VIOLATION = "Guardrail Violation"
