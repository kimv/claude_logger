"""Recording who spawned whom, out of the events that let it be seen.

No hook payload names a parent — `SubagentStart` carries only the child's own
id and type, confirmed from Claude Code's hook schema rather than from absence.
So the lineage is recorded by this project as it happens, out of the two events
that do expose an edge:

    PreToolUse   on the Agent tool   fires inside the spawner, so its agent_id
                                     is the parent's, and it arrives before the
                                     child exists: recorded as a pending spawn.
    PostToolUse  on the Agent tool   carries tool_response.agentId, the child's
                                     own id, so spawner and child are named
                                     together: an edge that cannot be wrong.

Between the two sits `SubagentStart`, which is where a child first needs its
parent. It claims a pending spawn of its own agent type that no edge accounts
for yet. What the claim is exact about is the parent and nothing else: several
spawns in flight that agree on the spawner all name the same parent, which is
what resolves a turn that spawned three subagents at once. Which of those
spawns this child came from, nothing says — `SubagentStart` does not arrive in
the order the calls were made — so a claim over several records that it could
not pair, and the model and the name on the spawn it took read as unobserved
until `PostToolUse` names the child. The spawn is accounted for either way,
because a pool that does not shrink as children start would offer the same
candidates to the next one. Only spawns disagreeing about the spawner make the
claim a guess, and `PostToolUse` corrects it in the map afterwards — the line
already written keeps a subtitle saying it was unconfirmed.

Claiming happens before the line is written, so `Subagent Start` names the
parent rather than a marker. An agent whose spawn was never observable — Claude
Code's own internal agents, which no registerable hook sees start — claims
nothing, and agent_ids says why when it comes to read the map back.

`SubagentStop` is the fourth event this watches, and the only one that is not
about an edge: it is the child speaking rather than the spawner, and what it
says is its own effort. That is recorded even when the payload carries none,
because for a model that takes no effort parameter the absence is the answer.

This module writes and never reads back. Reading is agent_ids.py, which is why
neither imports the other: what they share is the store and the vocabulary.
"""

import agent_effort
import lineage_record
import lineage_store
from hook_payload import HookPayload

# The tool Claude Code spawns a subagent through, and the agent type it means
# when the call does not say.
SPAWNING_TOOL_NAME = "Agent"
DEFAULT_AGENT_TYPE = "general-purpose"

_PRE_TOOL_USE_EVENT = "PreToolUse"
_POST_TOOL_USE_EVENT = "PostToolUse"
_SUBAGENT_START_EVENT = "SubagentStart"
_SUBAGENT_STOP_EVENT = "SubagentStop"


def observe(payload, lineage_root_path):
    """Record whatever this event makes observable about the lineage.

    Called before the line is written, so what it records is available to the
    same line. Returns True when the edge it recorded was a guess, which is the
    caller's cue to mark that line as unconfirmed; every other case, including
    every failure, returns False.
    """
    try:
        event = HookPayload(payload)
        hook_name = event.event_name
        session_id = event.session_id

        if hook_name == _PRE_TOOL_USE_EVENT and _is_spawning_tool(event):
            _record_pending_spawn(event, lineage_root_path, session_id)
        elif hook_name == _SUBAGENT_START_EVENT:
            return _claim_pending_spawn(event, lineage_root_path, session_id)
        elif hook_name == _POST_TOOL_USE_EVENT and _is_spawning_tool(event):
            _record_confirmed_edge(event, lineage_root_path, session_id)
        elif hook_name == _SUBAGENT_STOP_EVENT:
            _record_own_effort(event, lineage_root_path, session_id)
    except Exception:
        return False
    return False


def _is_spawning_tool(event):
    return event.tool_name == SPAWNING_TOOL_NAME


def _record_pending_spawn(event, lineage_root_path, session_id):
    """The spawner's side of an edge, noted while the child is still unnamed."""
    if not event.tool_use_id:
        return
    lineage_store.record_spawn(
        lineage_root_path,
        session_id,
        tool_use_id=event.tool_use_id,
        spawner=event.agent_id,
        agent_type=event.subagent_type or DEFAULT_AGENT_TYPE,
        model=event.requested_model,
        name=event.agent_name,
    )


def _claim_pending_spawn(event, lineage_root_path, session_id):
    """Match a starting subagent to its spawn; long for its four guards.

    A spawn run in the background is answered by its tool result before the
    child starts, so an agent the map already knows claims nothing.

    The oldest candidate is accounted for either way, so the pool shrinks as
    children start. `paired` is whether it is also the spawn this child came
    from: nothing orders `SubagentStart` by the calls that made it, so that
    needs one candidate standing and no earlier claim of the type having given
    up its own pairing, which would leave this one a remainder.
    """
    agent_id = event.agent_id
    if not agent_id:
        return False

    lineage = lineage_store.read(lineage_root_path, session_id)
    if lineage.knows(agent_id):
        return False

    agent_type = event.agent_type or DEFAULT_AGENT_TYPE
    candidates = lineage.unclaimed_spawns(agent_type)
    if not candidates:
        return False

    guess = len({spawn.spawner for spawn in candidates}) > 1
    oldest = candidates[0]
    lineage_store.record_edge(
        lineage_root_path,
        session_id,
        agent_id=agent_id,
        parent=oldest.spawner,
        tool_use_id=oldest.tool_use_id,
        source=lineage_record.SOURCE_CLAIM,
        guess=guess,
        paired=len(candidates) == 1 and lineage.pairing_is_forced(agent_type),
    )
    return guess


def _record_confirmed_edge(event, lineage_root_path, session_id):
    """The Agent tool naming the child it started, alongside its own spawner."""
    if not event.child_agent_id:
        return
    lineage_store.record_edge(
        lineage_root_path,
        session_id,
        agent_id=event.child_agent_id,
        parent=event.agent_id,
        tool_use_id=event.tool_use_id,
        source=lineage_record.SOURCE_TOOL_RESULT,
        guess=False,
        model=event.resolved_model,
    )


def _record_own_effort(event, lineage_root_path, session_id):
    """A subagent's own effort, off a payload that subagent itself triggered.

    Recorded even when the payload carries none, because for a model that takes
    no effort parameter that absence is the answer rather than a gap.
    """
    if not event.agent_id:
        return
    lineage_store.record_detail(
        lineage_root_path, session_id, agent_id=event.agent_id,
        effort=agent_effort.observed(event))
