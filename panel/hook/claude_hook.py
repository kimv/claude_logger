"""Entry point for every Claude Code hook that feeds the panel.

Claude Code runs this as a plain subprocess and writes the event to its stdin
as JSON. One script serves every registered hook: the lineage is observed
first, so the row about to be written can use it, then the event is routed. A
row is identity plus an optional skill plus ctx — ctx on every row is what
keeps the panel live, per
notes/features/telemetry/adrs/contextMeasuredReadsEstimated.md. A finished
read writes a `file_reads` row too, and a session row says why the session
started, which is what marks a compaction; a compaction the agent's transcript
shows writes a `compactions` row, once. A finished Agent call writes nothing,
existing only to confirm the edge its child had to claim. A session starting
also points the per-user folder's launcher at this copy of the code, per
notes/features/telemetry/adrs/launcherFollowsCode.md. Claude Code feeds a
hook's stdout back into the model's context, so stdout stays empty: a failure
is one stderr line, and the exit is always 0.
"""

import json
import os
import sys
from collections import namedtuple

_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

try:
    from panel import clock
    from panel import config
    from panel.hook import compaction
    from panel.hook import file_read
    from panel.hook import launcher_install
    from panel.hook import skill_command
    from panel.hook import spawns
    from panel.hook import transcript
    from panel.hook.identity import Identity
    from panel.hook.payload import HookPayload
    from panel.repository import event_repository
    from panel.values import MAIN_AGENT_ID, UNKNOWN_SKILL_NAME
except Exception as error:
    if __name__ != "__main__":
        raise
    print("claude_hook import failed: {}".format(error), file=sys.stderr)
    raise SystemExit(0)

_SESSION_START_EVENT = "SessionStart"
_SESSION_EVENTS = frozenset(
    {_SESSION_START_EVENT, "Stop", "SubagentStart", "SubagentStop"})
_PRE_TOOL_USE_EVENT = "PreToolUse"
_POST_TOOL_USE_EVENT = "PostToolUse"
_USER_PROMPT_SUBMIT_EVENT = "UserPromptSubmit"
_SKILL_TOOL_NAME = "Skill"
_BASH_TOOL_NAME = "Bash"
_READ_TOOL_NAMES = frozenset({"Read", "Grep", "Glob"})

_FAILURE_PREFIX = "claude-hook panel failed: "

Route = namedtuple("Route", "events_row skill file_read")

NO_ROW = Route(events_row=False, skill=None, file_read=False)
EVENT_ROW = Route(events_row=True, skill=None, file_read=False)
READ_ROW = Route(events_row=True, skill=None, file_read=True)


def route(payload):
    """Which rows this payload writes: an events row, its skill, a read row.

    v2 stores no event name; a row says who was heard from and what it cost,
    so routing decides only whether to write, not what to call it.
    """
    event = HookPayload(payload)
    name = event.event_name
    if name in _SESSION_EVENTS:
        return EVENT_ROW
    if name == _USER_PROMPT_SUBMIT_EVENT:
        return _typed_skill_route(event)
    if name == _PRE_TOOL_USE_EVENT:
        return _pre_tool_route(event)
    if name == _POST_TOOL_USE_EVENT:
        return _post_tool_route(event)
    return NO_ROW


def _typed_skill_route(event):
    """A row only when the prompt is a slash command a real skill answers to.

    skill_command holds the whole of that judgement; every other prompt is
    silence rather than a guess.
    """
    name = skill_command.resolve(event.prompt, event.cwd)
    if name is None:
        return NO_ROW
    return Route(events_row=True, skill=name, file_read=False)


def _pre_tool_route(event):
    """A Skill call writes its skill's name; an Agent call an identity-only
    row, which is what keeps the spawner's ctx fresh; other tools nothing."""
    if event.tool_name == _SKILL_TOOL_NAME:
        return Route(events_row=True,
                     skill=event.skill_name or UNKNOWN_SKILL_NAME,
                     file_read=False)
    if event.tool_name == spawns.SPAWNING_TOOL_NAME:
        return EVENT_ROW
    return NO_ROW


def _post_tool_route(event):
    """A finished read writes both rows; a finished Agent call writes none,
    spawns.observe having already confirmed the edge it exists for."""
    if event.tool_name in _READ_TOOL_NAMES:
        return READ_ROW
    if (event.tool_name == _BASH_TOOL_NAME
            and file_read.is_read_like_bash(event.tool_input)):
        return READ_ROW
    return NO_ROW


def resolve_context_tokens(payload, agent_id):
    """How full this agent's context was when it last spoke, or None.

    The payload's `transcript_path` names the session's transcript at every
    depth: the whole answer for the main thread, the starting point for a
    subagent, whose own turns are written elsewhere. NULL is an agent nothing
    has measured yet.
    """
    transcript_path = HookPayload(payload).transcript_path
    if agent_id == MAIN_AGENT_ID:
        return transcript.resolve_context(transcript_path)
    return transcript.resolve_subagent_context(transcript_path, agent_id)


def handle(payload):
    """One payload, start to finish. Returns the Route taken.

    The lineage is recorded first so the rows about to be written can use it:
    a subagent's own SubagentStart is what claims its spawn. The events row
    lands before the read row measuring the same call, and every event that
    writes one offers the compactions its agent's transcript now shows. The
    launcher is installed last, so that nothing it does can cost a row.
    """
    spawns.observe(payload, config.lineage_root_path())
    routed = route(payload)
    if routed.events_row:
        _append_event(payload, routed.skill)
        compaction.record(payload)
    if routed.file_read:
        file_read.record(payload)
    if HookPayload(payload).event_name == _SESSION_START_EVENT:
        launcher_install.install()
    return routed


def _append_event(payload, skill):
    """One events row: identity, the optional skill, the agent's own ctx."""
    settled = Identity.of(payload, config.lineage_root_path())
    return event_repository.append(config.db_path(), event_repository.Entry(
        at=clock.now_iso(),
        skill=skill,
        start_source=_start_source(payload, skill),
        context_tokens=resolve_context_tokens(payload, settled.agent_id),
        **settled.columns))


def _start_source(payload, skill):
    """Why the session started, on the session's own row and never on the
    skill rows the loader writes beside it: a compaction is one boundary
    rather than one per skill re-injected at it
    (notes/features/telemetry/adrs/cutAtTheCompaction.md)."""
    return None if skill else HookPayload(payload).source


def log_skill(payload, skill_name):
    """One skill events row for the session-start loader; returns whether it
    landed.

    The loader is the only writer for an auto-loaded skill, per
    notes/features/hook/adrs/loaderLogsSkill.md. A payload naming no session
    writes nothing — the row would belong to nothing — and no failure ever
    raises out of a hook.
    """
    try:
        if not HookPayload(payload).session_id:
            return False
        return _append_event(payload, skill_name or UNKNOWN_SKILL_NAME)
    except Exception:
        return False


def main():
    """Stdin to rows: any failure is one stderr line, and the exit always 0."""
    try:
        handle(json.load(sys.stdin))
    except Exception as error:
        print("{}{}".format(_FAILURE_PREFIX, error), file=sys.stderr)
    sys.exit(0)


if __name__ == "__main__":
    main()
