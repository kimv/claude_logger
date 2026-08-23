"""Entry point for every Claude Code hook that feeds the logger.

Claude Code runs a hook as a plain subprocess and writes the event to its stdin
as JSON. One script serves every registered hook: it reads that JSON, works out
which ClaudeEvent the event describes, and writes a single log entry for it.

Skills have no event of their own. Claude Code runs one through a tool named
"Skill", so a triggered skill arrives as a PreToolUse event whose tool_name is
that string. A skill Claude picks by itself and one typed as a slash command
both take that same path.

Three ids go on every line. session_id holds the same value at every depth: a
subagent shares the session id of the Claude Code window that started it, so it
already links a subagent's lines back to their session and needs no lookup.
agent_id names the subagent a hook fired inside; Claude Code sends it only from
inside one, so its absence is what marks the main thread, which is logged as
"main".

No hook payload carries a parent agent, so the parent is read from the sidecar
Claude Code writes beside every subagent transcript,
<session dir>/subagents/agent-<agent id>.meta.json. That file holds
parentAgentId once a subagent was spawned by another subagent, and omits it at
spawnDepth 1, where the main thread spawned it. The sidecar is internal to
Claude Code and undocumented, so every read of it is guarded: a missing,
unreadable or unexpected file logs UNKNOWN_PARENT_AGENT_ID rather than a wrong
parent, which keeps a gap distinguishable from a genuine root's null.

One event cannot be served this way. Claude Code writes the sidecar only after
the SubagentStart hook returns, so at SubagentStart the file does not exist yet
and cannot be waited for: the hook blocks the very creation that would write it.
A starting subagent therefore logs UNKNOWN_PARENT_AGENT_ID, and its parent is
recorded on the SubagentStop line that closes it, by which time the sidecar is
long written. The hierarchy is still complete in the log, it is just the stop
line rather than the start line that carries the edge.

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
from logger import Logger, LogsConfig, UNKNOWN_PARENT_AGENT_ID  # noqa: E402

_EVENT_NAME_FIELD = "hook_event_name"
_SESSION_ID_FIELD = "session_id"
_AGENT_ID_FIELD = "agent_id"
_TRANSCRIPT_PATH_FIELD = "transcript_path"
_AGENT_TRANSCRIPT_PATH_FIELD = "agent_transcript_path"
_TOOL_NAME_FIELD = "tool_name"
_TOOL_USE_EVENT_NAME = "PreToolUse"
_SKILL_TOOL_NAME = "Skill"
_MAIN_AGENT_ID = "main"
_TODO_MESSAGE = "TODO message goes here"
_FAILURE_PREFIX = "claude-hook logger failed: "

# The parts of the sidecar Claude Code writes beside a subagent transcript, and
# of the paths that lead to it.
_PARENT_AGENT_ID_KEY = "parentAgentId"
_SPAWN_DEPTH_KEY = "spawnDepth"
_FIRST_SPAWN_DEPTH = 1
_TRANSCRIPT_EXTENSION = ".jsonl"
_META_EXTENSION = ".meta.json"
_SUBAGENTS_DIR_NAME = "subagents"
_AGENT_FILE_PREFIX = "agent-"

# Claude Code's own event names against what the log file calls them.
# PermissionRequest stays commented out: the event exists, but its payload has
# never been seen here, so registering it would log a shape nothing has checked.
_EVENTS_BY_HOOK_NAME = {
    "SessionStart": ClaudeEvent.SESSION_START,
    "SubagentStart": ClaudeEvent.SUBAGENT_START,
    "SubagentStop": ClaudeEvent.SUBAGENT_WORK_DONE,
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


def resolve_session_id(payload):
    """The session id, shared by the main thread and every subagent under it."""
    return payload.get(_SESSION_ID_FIELD)


def resolve_agent_id(payload):
    """The subagent a hook fired inside, or "main" for the main thread.

    Claude Code sends agent_id only from inside a subagent, so an absent one
    identifies the main thread rather than standing for a value it failed to
    supply.
    """
    return payload.get(_AGENT_ID_FIELD) or _MAIN_AGENT_ID


def resolve_meta_path(payload, agent_id):
    """Path of the sidecar beside a subagent's transcript, or None.

    SubagentStop names the subagent's own transcript, so that path only needs
    its extension swapped. Every other event names the session transcript,
    <session dir>.jsonl, whose subagents sit in a directory beside it. A path
    that is not a transcript at all gives None, leaving the caller to treat the
    parent as unknown instead of opening something unrelated.
    """
    agent_transcript = payload.get(_AGENT_TRANSCRIPT_PATH_FIELD)
    if agent_transcript:
        base, extension = os.path.splitext(
            os.path.expanduser(agent_transcript))
        if extension != _TRANSCRIPT_EXTENSION:
            return None
        return base + _META_EXTENSION

    transcript = payload.get(_TRANSCRIPT_PATH_FIELD)
    if not transcript:
        return None
    session_dir, extension = os.path.splitext(os.path.expanduser(transcript))
    if extension != _TRANSCRIPT_EXTENSION:
        return None
    meta_name = "{}{}{}".format(_AGENT_FILE_PREFIX, agent_id, _META_EXTENSION)
    return os.path.join(session_dir, _SUBAGENTS_DIR_NAME, meta_name)


def read_sidecar(meta_path):
    """The sidecar's contents as a dict, or None if it is not one.

    Reading is deliberately a single attempt. SubagentStart is the only event
    that finds the file absent, and Claude Code does not write it until that
    hook has returned, so retrying there would hold up the subagent being
    started without ever finding anything.
    """
    try:
        with open(meta_path) as meta_file:
            meta = json.load(meta_file)
    except Exception:
        return None
    return meta if isinstance(meta, dict) else None


def resolve_parent_agent_id(payload):
    """The agent that spawned the one this hook fired inside.

    The main thread is a root, so it has no parent at all. A subagent's parent
    lives in the sidecar beside its transcript: parentAgentId when another
    subagent spawned it, and nothing at spawnDepth 1, where the main thread
    did. The file is internal to Claude Code, so anything unexpected about it
    resolves to UNKNOWN_PARENT_AGENT_ID rather than to a guess. At SubagentStart
    it is not there at all yet, which is that same unknown rather than a
    separate case.
    """
    agent_id = payload.get(_AGENT_ID_FIELD)
    if not agent_id:
        return None

    meta_path = resolve_meta_path(payload, agent_id)
    if meta_path is None:
        return UNKNOWN_PARENT_AGENT_ID
    meta = read_sidecar(meta_path)
    if meta is None:
        return UNKNOWN_PARENT_AGENT_ID

    parent_agent_id = meta.get(_PARENT_AGENT_ID_KEY)
    if parent_agent_id:
        return parent_agent_id
    if meta.get(_SPAWN_DEPTH_KEY) == _FIRST_SPAWN_DEPTH:
        return _MAIN_AGENT_ID
    return UNKNOWN_PARENT_AGENT_ID


def log_event(event, payload):
    """One entry: the event name as a title, over the placeholder message."""
    Logger(LogsConfig()).log(
        message=_TODO_MESSAGE,
        sessionId=resolve_session_id(payload),
        agentId=resolve_agent_id(payload),
        parentAgentId=resolve_parent_agent_id(payload),
        title=event.value,
        subtitle=None,
    )


def main():
    try:
        payload = json.load(sys.stdin)
        event = resolve_event(payload)
        if event is not None:
            log_event(event, payload)
    except Exception as error:
        print("{}{}".format(_FAILURE_PREFIX, error))
    sys.exit(0)


if __name__ == "__main__":
    main()
