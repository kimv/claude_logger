"""The three agent ids a log line carries, and the lineage behind the parent.

Claude Code sends `agent_id` in a hook payload only from inside a subagent, so
its absence is what identifies the main thread, which is logged as
`---MAIN AGENT---`.

No payload names a parent — `SubagentStart` carries only the child's own id and
type, confirmed from Claude Code's hook schema rather than from absence. The
parent therefore comes from a lineage map this project records itself, in
lineage_store.py, out of the two events that do expose an edge:

    PreToolUse   on the Agent tool   fires inside the spawner, so its agent_id
                                     is the parent's, and it arrives before the
                                     child exists: recorded as a pending spawn.
    PostToolUse  on the Agent tool   carries tool_response.agentId, the child's
                                     own id, so spawner and child are named
                                     together: an edge that cannot be wrong.

Between the two sits `SubagentStart`, which is where a child first needs its
parent. It claims a pending spawn of its own agent type that no edge accounts
for yet, oldest first. With one spawn in flight that is exact; with several
that agree on the spawner it is still exact, which is what resolves a turn that
spawned three subagents at once. Only spawns disagreeing about the spawner make
the claim a guess, and `PostToolUse` corrects it in the map afterwards — the
line already written keeps a subtitle saying it was unconfirmed.

Claiming happens before the line is written, so `Subagent Start` names the
parent rather than a marker. An agent whose spawn was never observable — Claude
Code's own internal agents, which no registerable hook sees start — claims
nothing and reads `UNKNOWN_PARENT_AGENT_ID`. That gap must stay distinguishable
from a genuine root's null, so it is never filled with a guess.

No payload about a subagent says what model or effort it runs at either — a
`SubagentStart` carries an id and an agent type and nothing else — so those
come from the same lineage map. They arrive from different places and at
different times:

    model    the `Agent` call names what it asked for, and the tool result
             later names what Claude Code resolved, which is a full model id
             and is right even when the call named none.
    effort   only the child itself says. `SubagentStop` carries the child's own
             `effort.level`, which is why a subagent's effort is not known
             until it has finished.

The effort on a spawner's payload is the spawner's and is not the child's: a
`sonnet` parent at `xhigh` spawning a `haiku` child logs `xhigh` for a child
running at no effort at all, because Haiku takes no effort parameter. So it is
never read from there. `Subagent Start` therefore says `UNKNOWN_EFFORT`, and
`Subagent Work Done` says what the agent actually ran at.

Anything nothing observed stays None, and the caller spells the gap out rather
than filling it.

Claude Code writes a sidecar of its own beside each subagent transcript. It is
undocumented, and absent for most subagents, so nothing here opens it.
"""

import lineage_store
from logger import UNKNOWN_PARENT_AGENT_ID

# Three dashes each side, so the main thread is unmistakable in the agent id
# column next to the hex ids of the subagents under it.
MAIN_AGENT_ID = "---MAIN AGENT---"

# The tool Claude Code spawns a subagent through, and the agent type it means
# when the call does not say.
SPAWNING_TOOL_NAME = "Agent"
DEFAULT_AGENT_TYPE = "general-purpose"

_EVENT_NAME_FIELD = "hook_event_name"
_SESSION_ID_FIELD = "session_id"
_AGENT_ID_FIELD = "agent_id"
_AGENT_TYPE_FIELD = "agent_type"
_TOOL_NAME_FIELD = "tool_name"
_TOOL_INPUT_FIELD = "tool_input"
_TOOL_RESPONSE_FIELD = "tool_response"
_TOOL_USE_ID_FIELD = "tool_use_id"
_EFFORT_FIELD = "effort"

_SUBAGENT_TYPE_KEY = "subagent_type"
_MODEL_KEY = "model"
_EFFORT_LEVEL_KEY = "level"
_CHILD_AGENT_ID_KEY = "agentId"
_RESOLVED_MODEL_KEY = "resolvedModel"

_PRE_TOOL_USE_EVENT = "PreToolUse"
_POST_TOOL_USE_EVENT = "PostToolUse"
_SUBAGENT_START_EVENT = "SubagentStart"
_SUBAGENT_STOP_EVENT = "SubagentStop"


def resolve_agent_id(payload):
    """The subagent a hook fired inside, or the main thread's label."""
    return payload.get(_AGENT_ID_FIELD) or MAIN_AGENT_ID


def resolve_parent_agent_id(payload, lineage_root_path):
    """The agent that spawned the one this hook fired inside.

    None for the main thread, which is a root and has no parent. For a subagent
    it is whatever the lineage map holds, with a null parent — the main thread
    spawned it — read back as the main thread's label. An agent the map does
    not know resolves to UNKNOWN_PARENT_AGENT_ID rather than to a guess.
    """
    try:
        agent_id = payload.get(_AGENT_ID_FIELD)
        if not agent_id:
            return None

        records = lineage_store.read(
            lineage_root_path, payload.get(_SESSION_ID_FIELD))
        edges = lineage_store.fold_edges(records)
        if agent_id not in edges:
            return UNKNOWN_PARENT_AGENT_ID
        parent = edges[agent_id]
        return MAIN_AGENT_ID if parent is None else parent
    except Exception:
        return UNKNOWN_PARENT_AGENT_ID


def resolve_spawn_details(payload, lineage_root_path):
    """The model and effort of the agent this hook fired inside.

    A lineage_store.Details, either field None when nothing observed it, and
    None for the main thread, which nothing spawned and which therefore has no
    spawn to read. Every failure reads as unobserved rather than raising, the
    same as everything else the lineage answers.
    """
    try:
        agent_id = payload.get(_AGENT_ID_FIELD)
        if not agent_id:
            return None

        records = lineage_store.read(
            lineage_root_path, payload.get(_SESSION_ID_FIELD))
        return lineage_store.fold_details(records).get(
            agent_id, lineage_store.Details(model=None, effort=None))
    except Exception:
        return lineage_store.Details(model=None, effort=None)


def observe(payload, lineage_root_path):
    """Record whatever this event makes observable about the lineage.

    Called before the line is written, so what it records is available to the
    same line. Returns True when the edge it recorded was a guess, which is the
    caller's cue to mark that line as unconfirmed; every other case, including
    every failure, returns False.
    """
    try:
        hook_name = payload.get(_EVENT_NAME_FIELD)
        session_id = payload.get(_SESSION_ID_FIELD)

        if hook_name == _PRE_TOOL_USE_EVENT and _is_spawning_tool(payload):
            _record_pending_spawn(payload, lineage_root_path, session_id)
        elif hook_name == _SUBAGENT_START_EVENT:
            return _claim_pending_spawn(payload, lineage_root_path, session_id)
        elif hook_name == _POST_TOOL_USE_EVENT and _is_spawning_tool(payload):
            _record_confirmed_edge(payload, lineage_root_path, session_id)
        elif hook_name == _SUBAGENT_STOP_EVENT:
            _record_own_effort(payload, lineage_root_path, session_id)
    except Exception:
        return False
    return False


def _is_spawning_tool(payload):
    return payload.get(_TOOL_NAME_FIELD) == SPAWNING_TOOL_NAME


def _record_pending_spawn(payload, lineage_root_path, session_id):
    """The spawner's side of an edge, noted while the child is still unnamed."""
    tool_use_id = payload.get(_TOOL_USE_ID_FIELD)
    if not tool_use_id:
        return
    tool_input = payload.get(_TOOL_INPUT_FIELD)
    if not isinstance(tool_input, dict):
        tool_input = {}
    lineage_store.record_spawn(
        lineage_root_path,
        session_id,
        tool_use_id=tool_use_id,
        spawner=payload.get(_AGENT_ID_FIELD),
        agent_type=tool_input.get(_SUBAGENT_TYPE_KEY) or DEFAULT_AGENT_TYPE,
        model=tool_input.get(_MODEL_KEY),
    )


def _claim_pending_spawn(payload, lineage_root_path, session_id):
    """Match a starting subagent to the spawn it came from. True if it guessed.

    A spawn run in the background is answered by its tool result before the
    child starts, so an agent the map already knows claims nothing.
    """
    agent_id = payload.get(_AGENT_ID_FIELD)
    if not agent_id:
        return False

    records = lineage_store.read(lineage_root_path, session_id)
    if agent_id in lineage_store.fold_edges(records):
        return False

    claimed = lineage_store.claimed_tool_use_ids(records)
    agent_type = payload.get(_AGENT_TYPE_FIELD) or DEFAULT_AGENT_TYPE
    candidates = [spawn for spawn in lineage_store.spawns(records)
                  if spawn.tool_use_id not in claimed
                  and spawn.agent_type == agent_type]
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
        source=lineage_store.SOURCE_CLAIM,
        guess=guess,
    )
    return guess


def _record_confirmed_edge(payload, lineage_root_path, session_id):
    """The Agent tool naming the child it started, alongside its own spawner."""
    tool_response = payload.get(_TOOL_RESPONSE_FIELD)
    if not isinstance(tool_response, dict):
        return
    child_agent_id = tool_response.get(_CHILD_AGENT_ID_KEY)
    if not child_agent_id:
        return
    lineage_store.record_edge(
        lineage_root_path,
        session_id,
        agent_id=child_agent_id,
        parent=payload.get(_AGENT_ID_FIELD),
        tool_use_id=payload.get(_TOOL_USE_ID_FIELD),
        source=lineage_store.SOURCE_TOOL_RESULT,
        guess=False,
        model=tool_response.get(_RESOLVED_MODEL_KEY),
    )


def _record_own_effort(payload, lineage_root_path, session_id):
    """A subagent's own effort, off a payload that subagent itself triggered.

    Recorded even when the payload carries none, because for a model that takes
    no effort parameter that absence is the answer rather than a gap.
    """
    agent_id = payload.get(_AGENT_ID_FIELD)
    if not agent_id:
        return
    lineage_store.record_detail(
        lineage_root_path, session_id, agent_id=agent_id,
        effort=_resolve_effort_level(payload))


def _resolve_effort_level(payload):
    """The effort the agent this hook fired in is running at, or None.

    Claude Code omits it for the models that take no effort parameter, and for
    the session lifecycle hooks — SubagentStart among them, which is why a
    starting subagent's effort cannot be answered and its stop's can.
    """
    effort = payload.get(_EFFORT_FIELD)
    if not isinstance(effort, dict):
        return None
    return effort.get(_EFFORT_LEVEL_KEY)
