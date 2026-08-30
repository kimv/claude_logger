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
nothing and reads `PARENT_CLAIM_NOT_FOUND`, the same marker a claim reads when
every unclaimed spawn belongs to a different agent type. A claim that did match
something, but a later tool result proved it wrong, reads
`PARENT_CLAIM_CONTRADICTED` instead. Either way the gap must stay
distinguishable from a genuine root's null, so it is never filled with a guess.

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

The effort on a payload always belongs to the agent the hook fired inside, and
never to any other agent that payload mentions: a `sonnet` parent at `xhigh`
spawning a `haiku` child would log `xhigh` for a child running at no effort at
all, because Haiku takes no effort parameter. So a spawner's effort is read as
the spawner's own and never as its child's. `Subagent Start` therefore says
`UNKNOWN_EFFORT` — nothing has observed the child yet — and `Subagent Work
Done` says what the agent actually ran at.

The main thread is the one agent the map cannot answer for, because nothing
spawned it. Its effort is on its own payloads, wherever Claude Code sends one:
`PreToolUse` and `Stop` carry it, `SessionStart` and `SessionEnd` do not. Its
model is on no payload at all. Both come from its transcript instead, which is
what answers the events that carry no effort of their own — see transcript.py.

## The two names

Neither the session's name nor the agent's is on a payload in any form this
project can rely on, so both are read the same way the model is: from wherever
Claude Code does write them down. The evidence is
[[Neither name is on the payload]]; the short of it is three sources.

    session name   the transcript, whose `custom-title` and `ai-title` records
                   Claude Code re-appends as the session runs. `SessionStart`
                   and `UserPromptSubmit` also carry a `session_title` field,
                   and it is preferred on those two events because it is the
                   more current of the two — but it holds a title set by hand
                   and is empty for every session that only ever had a
                   generated one.
    agent name     for a subagent, the `name` the `Agent` call gave it, out of
                   the lineage map; for the main thread, the transcript's
                   `agent-name` record, which only an `--agent` session has.
    agent type     the fallback for both, and the one of the three that is on
                   the payload — `agent_type`, present whenever the hook fired
                   inside a subagent, and on the main thread of an `--agent`
                   session.

The session name is the same at every depth, exactly as the session id is: a
subagent's `transcript_path` points at the session's transcript and not at its
own, so one read answers for every agent under it.

An ordinary main thread ends up with no name at all, and that is written as
NULL rather than as a marker — it is a fact about the session, the same shape
as the NULL parent of a root agent, and not a gap in what was observed.

Anything nothing observed stays None, and the caller spells the gap out rather
than filling it.

Claude Code writes a sidecar of its own beside each subagent transcript. It is
undocumented, and absent for most subagents, so nothing here opens it.
"""

import lineage_store
import transcript
from logger import (MAIN_AGENT_ID, PARENT_CLAIM_CONTRADICTED,
                    PARENT_CLAIM_NOT_FOUND, UNKNOWN_PARENT_AGENT_ID)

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
_TRANSCRIPT_PATH_FIELD = "transcript_path"
_SESSION_TITLE_FIELD = "session_title"

_SUBAGENT_TYPE_KEY = "subagent_type"
_NAME_KEY = "name"
_MODEL_KEY = "model"
_EFFORT_LEVEL_KEY = "level"
_CHILD_AGENT_ID_KEY = "agentId"
_RESOLVED_MODEL_KEY = "resolvedModel"

_PRE_TOOL_USE_EVENT = "PreToolUse"
_POST_TOOL_USE_EVENT = "PostToolUse"
_PERMISSION_REQUEST_EVENT = "PermissionRequest"
_SUBAGENT_START_EVENT = "SubagentStart"
_SUBAGENT_STOP_EVENT = "SubagentStop"
_STOP_EVENT = "Stop"

# What resolve_details answers when it knows nothing at all — a map with no
# record of the agent, or a failure while reading one. Spelled once so the two
# cases cannot drift apart.
_NOTHING_KNOWN = lineage_store.Details(model=None, effort=None, name=None)

# The events Claude Code puts an effort on, whenever the agent's model takes an
# effort parameter at all. That makes an absent effort on one of these an
# answer — this model has none — where on any other event it is only silence.
# The session lifecycle events are the other kind: SessionStart, SessionEnd and
# SubagentStart never carry one, whatever the model.
#
# PermissionRequest belongs to the first kind. Claude Code's own hook input
# schema says the effort field is "present for hooks that fire within a
# tool-use context (PreToolUse, PostToolUse, Stop, SubagentStop, etc.) on a
# model that supports the effort parameter", and a permission request is a
# tool-use context: it is a question about a specific pending tool call.
_EFFORT_BEARING_EVENTS = (_PRE_TOOL_USE_EVENT, _POST_TOOL_USE_EVENT,
                          _PERMISSION_REQUEST_EVENT, _STOP_EVENT,
                          _SUBAGENT_STOP_EVENT)


def resolve_agent_id(payload):
    """The subagent a hook fired inside, or the main thread's label."""
    return payload.get(_AGENT_ID_FIELD) or MAIN_AGENT_ID


def resolve_session_name(payload):
    """What this session is called, or None when nothing has named it yet.

    A `session_title` on the payload wins, because it is the current value at
    the moment the hook fired rather than the last one written to a file — but
    only two events carry the field at all, and it holds a title set by hand
    and never the generated one, so almost every line falls through to the
    transcript.

    None is the ordinary state of a session Claude Code has not yet generated a
    title for, which is every session for its first turn or two and every
    headless run that finishes inside one. The caller names that gap rather
    than leaving the column blank.
    """
    try:
        title = payload.get(_SESSION_TITLE_FIELD)
        if isinstance(title, str) and title:
            return title
        return transcript.resolve_names(
            payload.get(_TRANSCRIPT_PATH_FIELD)).session
    except Exception:
        return None


def resolve_parent_agent_id(payload, lineage_root_path):
    """The agent that spawned the one this hook fired inside.

    None for the main thread, which is a root and has no parent. For a subagent
    it is whatever the lineage map holds, with a null parent — the main thread
    spawned it — read back as the main thread's label. An agent the map does
    not know resolves to one of two markers naming why, rather than to a
    guess: PARENT_CLAIM_CONTRADICTED when SubagentStart did claim a spawn but a
    later tool result proved that claim wrong, PARENT_CLAIM_NOT_FOUND when it
    never had anything to claim in the first place — including every subagent
    Claude Code starts internally, which no registerable hook ever sees spawn.
    UNKNOWN_PARENT_AGENT_ID is the fallback for a failure neither of those two
    explains.
    """
    try:
        agent_id = payload.get(_AGENT_ID_FIELD)
        if not agent_id:
            return None

        records = lineage_store.read(
            lineage_root_path, payload.get(_SESSION_ID_FIELD))
        edges = lineage_store.fold_edges(records)
        if agent_id in edges:
            parent = edges[agent_id]
            return MAIN_AGENT_ID if parent is None else parent
        if agent_id in lineage_store.contradicted_agents(records):
            return PARENT_CLAIM_CONTRADICTED
        return PARENT_CLAIM_NOT_FOUND
    except Exception:
        return UNKNOWN_PARENT_AGENT_ID


def resolve_details(payload, lineage_root_path):
    """The model, effort and name of the agent this hook fired inside.

    Always a lineage_store.Details, with any field None when nothing observed
    it, so that the caller has one shape to spell gaps out of. Every failure
    reads as unobserved rather than raising, the same as everything else the
    lineage answers.

    The two agents are answered from different places. For a subagent the map
    holds the model and the name, from the spawn that started it, and the
    effort from its own stop. For the main thread there is no spawn to read, so
    the model and the name come from its transcript and the effort from this
    very payload.

    An effort spelled out on this payload wins in both cases, because it is the
    firing agent's own and is about the turn happening now. What was recorded
    earlier comes next — the map for a subagent, the last completed turn for
    the main thread, which is what answers a session ending. Only then comes
    this payload's silence, which on an effort bearing event means the model
    takes no effort parameter: an answer, but the weakest of the three.

    The name falls back to the payload's own agent type, which is the last
    thing either agent can be called: a subagent that was spawned without a
    name is known by its type, and so is the main thread of a session started
    with `--agent`. An ordinary main thread has neither and stays None.
    """
    try:
        agent_id = payload.get(_AGENT_ID_FIELD)
        if not agent_id:
            turn = transcript.resolve(payload.get(_TRANSCRIPT_PATH_FIELD))
            names = transcript.resolve_names(
                payload.get(_TRANSCRIPT_PATH_FIELD))
            return lineage_store.Details(
                model=turn.model,
                effort=(_resolve_effort_level(payload) or turn.effort
                        or _own_effort(payload)),
                name=names.agent or payload.get(_AGENT_TYPE_FIELD))

        records = lineage_store.read(
            lineage_root_path, payload.get(_SESSION_ID_FIELD))
        known = lineage_store.fold_details(records).get(
            agent_id, _NOTHING_KNOWN)
        return lineage_store.Details(
            model=known.model,
            effort=(_resolve_effort_level(payload) or known.effort
                    or _own_effort(payload)),
            name=known.name or payload.get(_AGENT_TYPE_FIELD))
    except Exception:
        return _NOTHING_KNOWN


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
        name=tool_input.get(_NAME_KEY),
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
        effort=_own_effort(payload))


def _own_effort(payload):
    """What this payload says the agent it fired in is running at, or None.

    None means nothing was said, which is every event outside a tool use
    context — SessionStart, SessionEnd and SubagentStart never carry an effort,
    whatever the model. On an event that does carry one, an absent effort is
    itself the answer and reads as NO_EFFORT: this agent's model takes no
    effort parameter. Those two must not collapse into each other, since one is
    a fact about the model and the other a gap in what was observed.
    """
    level = _resolve_effort_level(payload)
    if level:
        return level
    if payload.get(_EVENT_NAME_FIELD) in _EFFORT_BEARING_EVENTS:
        return lineage_store.NO_EFFORT
    return None


def _resolve_effort_level(payload):
    """The effort level on the payload, or None when it carries none."""
    effort = payload.get(_EFFORT_FIELD)
    if not isinstance(effort, dict):
        return None
    return effort.get(_EFFORT_LEVEL_KEY)
