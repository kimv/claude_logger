"""Recording who spawned whom, out of the events that let it be seen.

No hook payload names a parent, so the lineage is recorded as it happens:
PreToolUse on the Agent tool is the spawner's side of an edge, PostToolUse its
tool result naming the child, SubagentStart the child claiming a pending
spawn, SubagentStop the child's own effort. This module writes and never
reads back; identity.py reads, and what they share is the repository and the
vocabulary. Claim rules per notes/features/agentIds/adrs/parentLineage.md.
"""

from panel.hook import effort
from panel.hook import lineage_record
from panel.hook import lineage_repository
from panel.hook.payload import HookPayload

SPAWNING_TOOL_NAME = "Agent"
DEFAULT_AGENT_TYPE = "general-purpose"

_PRE_TOOL_USE_EVENT = "PreToolUse"
_POST_TOOL_USE_EVENT = "PostToolUse"
_SUBAGENT_START_EVENT = "SubagentStart"
_SUBAGENT_STOP_EVENT = "SubagentStop"


def observe(payload, lineage_root_path):
    """Record whatever this event makes observable about the lineage.

    Called before any row is written, so what it records is available to the
    same row. Returns nothing, and every failure is swallowed.
    """
    try:
        event = HookPayload(payload)
        hook_name = event.event_name
        session_id = event.session_id
        if hook_name == _PRE_TOOL_USE_EVENT and _is_spawning_tool(event):
            _record_pending_spawn(event, lineage_root_path, session_id)
        elif hook_name == _SUBAGENT_START_EVENT:
            _claim_pending_spawn(event, lineage_root_path, session_id)
        elif hook_name == _POST_TOOL_USE_EVENT and _is_spawning_tool(event):
            _record_confirmed_edge(event, lineage_root_path, session_id)
        elif hook_name == _SUBAGENT_STOP_EVENT:
            _record_own_effort(event, lineage_root_path, session_id)
    except Exception:
        return


def _is_spawning_tool(event):
    return event.tool_name == SPAWNING_TOOL_NAME


def _record_pending_spawn(event, lineage_root_path, session_id):
    """The spawner's side of an edge, noted while the child is still unnamed."""
    if not event.tool_use_id:
        return
    lineage_repository.record_spawn(
        lineage_root_path,
        session_id,
        tool_use_id=event.tool_use_id,
        spawner=event.agent_id,
        agent_type=event.subagent_type or DEFAULT_AGENT_TYPE,
        model=event.requested_model,
        name=_spawn_label(event))


def _spawn_label(event):
    """The child's given name, else the task the call described; the agent
    type stays the reader's fallback, per
    notes/features/hook/adrs/namesNotOnPayload.md."""
    return event.agent_name or event.task_description


def _claim_pending_spawn(event, lineage_root_path, session_id):
    """Match a starting subagent to its spawn; long for its three guards.

    A spawn run in the background is answered by its tool result before the
    child starts, so an agent the map already knows claims nothing. The
    oldest candidate is accounted for either way, so the pool shrinks as
    children start; `paired` is whether it is also provably the spawn this
    child came from, per notes/features/agentIds/adrs/parentLineage.md.
    """
    agent_id = event.agent_id
    if not agent_id:
        return
    lineage = lineage_repository.read(lineage_root_path, session_id)
    if lineage.knows(agent_id):
        return
    agent_type = event.agent_type or DEFAULT_AGENT_TYPE
    candidates = lineage.unclaimed_spawns(agent_type)
    if not candidates:
        return
    oldest = candidates[0]
    lineage_repository.record_edge(
        lineage_root_path, session_id, agent_id=agent_id,
        parent=oldest.spawner, tool_use_id=oldest.tool_use_id,
        source=lineage_record.SOURCE_CLAIM,
        paired=len(candidates) == 1 and lineage.pairing_is_forced(agent_type))


def _record_confirmed_edge(event, lineage_root_path, session_id):
    """The Agent tool naming the child it started, alongside its own spawner."""
    if not event.child_agent_id:
        return
    lineage_repository.record_edge(
        lineage_root_path,
        session_id,
        agent_id=event.child_agent_id,
        parent=event.agent_id,
        tool_use_id=event.tool_use_id,
        source=lineage_record.SOURCE_TOOL_RESULT,
        model=event.resolved_model)


def _record_own_effort(event, lineage_root_path, session_id):
    """A subagent's own effort, off a payload that subagent itself triggered.

    Recorded even when the payload carries none, because for a model that
    takes no effort parameter that absence is the answer rather than a gap.
    """
    if not event.agent_id:
        return
    lineage_repository.record_detail(
        lineage_root_path, session_id, agent_id=event.agent_id,
        effort=effort.observed(event))
