"""Which compactions an agent's transcript shows, and the `compactions` row
saying so for each: the context Claude Code counted when it compacted, and
the prompt of the first call made after it.

The boundary record lands after every hook the compaction fires, so a
compaction is written by whichever later hook first sees its boundary with a
call after it, and refused by its uuid every time after that;
notes/features/telemetry/adrs/compactionsInOwnTable.md.
"""

from panel import clock, config
from panel.hook import transcript
from panel.hook.identity import resolve_agent_id
from panel.hook.payload import HookPayload
from panel.repository import compaction_repository
from panel.values import MAIN_AGENT_ID


def record(payload):
    """One `compactions` row per boundary the agent's tail shows with a call
    after it; returns how many landed, a boundary already written counting
    for nothing."""
    event = HookPayload(payload)
    agent_id = resolve_agent_id(payload)
    landed = 0
    for boundary in boundaries(event.transcript_path, agent_id):
        landed += compaction_repository.append(
            config.db_path(), _entry(event.session_id, agent_id, boundary))
    return landed


def boundaries(transcript_path, agent_id):
    """The agent's compactions off its own transcript: the session's file for
    the main thread, the subagent's own file for any other."""
    if agent_id == MAIN_AGENT_ID:
        return transcript.resolve_compactions(transcript_path)
    return transcript.resolve_subagent_compactions(transcript_path, agent_id)


def _entry(session_id, agent_id, boundary):
    return compaction_repository.Entry(
        at=clock.stored_iso(boundary.at), session_id=session_id,
        agent_id=agent_id, boundary_uuid=boundary.uuid,
        context_before=boundary.pre_tokens,
        context_after=boundary.context_after)
