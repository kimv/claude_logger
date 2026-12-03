"""Who an events row came from: the eight identity columns, settled in one place.

Merges v1's agent_ids and agent_origin — the split served three writers, and
one remains. Name sources per notes/features/hook/adrs/namesNotOnPayload.md;
parent markers per notes/features/agentIds/adrs/parentLineage.md; model, effort
and name capture per notes/features/hook/adrs/modelEffortFromSpawn.md; marker
semantics per notes/unknownLogValues.md. spawns.py writes the lineage this
reads back; neither imports the other.
"""

from panel import project_name
from panel.hook import effort
from panel.hook import lineage_record
from panel.hook import lineage_repository
from panel.hook import transcript
from panel.hook.payload import HookPayload
from panel.values import (MAIN_AGENT_ID, PARENT_CLAIM_CONTRADICTED,
                          PARENT_CLAIM_NOT_FOUND, UNKNOWN_AGENT_NAME,
                          UNKNOWN_EFFORT, UNKNOWN_MODEL,
                          UNKNOWN_PARENT_AGENT_ID, UNKNOWN_SESSION_NAME)


class Identity:
    """The eight identity columns of one events row, already marked."""

    def __init__(self, session_id, session_name, agent_id, agent_name,
                 parent_agent_id, model, effort, project):
        """Each one as it will be stored — no fallback is left to the caller."""
        self.session_id = session_id
        self.session_name = session_name
        self.agent_id = agent_id
        self.agent_name = agent_name
        self.parent_agent_id = parent_agent_id
        self.model = model
        self.effort = effort
        self.project = project

    @classmethod
    def of(cls, payload, lineage_root_path):
        """What the payload, the lineage map and the transcript say together."""
        details = resolve_details(payload, lineage_root_path)
        agent_id = resolve_agent_id(payload)
        return cls(
            session_id=HookPayload(payload).session_id,
            session_name=(resolve_session_name(payload)
                          or UNKNOWN_SESSION_NAME),
            agent_id=agent_id,
            agent_name=details.name or _nameless(agent_id),
            parent_agent_id=resolve_parent_agent_id(payload,
                                                    lineage_root_path),
            model=details.model or UNKNOWN_MODEL,
            effort=details.effort or UNKNOWN_EFFORT,
            project=project_name.of(HookPayload(payload).cwd))

    @property
    def columns(self):
        """The eight, keyed as the `events` table names them."""
        return {"session_id": self.session_id,
                "session_name": self.session_name,
                "agent_id": self.agent_id,
                "agent_name": self.agent_name,
                "parent_agent_id": self.parent_agent_id,
                "model": self.model,
                "effort": self.effort,
                "project": self.project}


def resolve_agent_id(payload):
    """The subagent the hook fired inside, or the main thread's label."""
    return HookPayload(payload).agent_id or MAIN_AGENT_ID


def resolve_session_name(payload):
    """What this session is called, or None when nothing has named it yet.

    A `session_title` on the payload wins, being current at the moment the
    hook fired — but only two events carry the field, and it holds a title
    set by hand, so almost every row falls through to the transcript, whose
    custom title beats its generated one.
    """
    try:
        event = HookPayload(payload)
        if isinstance(event.session_title, str) and event.session_title:
            return event.session_title
        return transcript.resolve_names(event.transcript_path).session
    except Exception:
        return None


def resolve_parent_agent_id(payload, lineage_root_path):
    """The agent that spawned the one this hook fired inside.

    None for the main thread, a root. For a subagent it is whatever the
    lineage map holds, a known NULL parent — the main thread spawned it —
    reading back as the main thread's label. An agent the map does not know
    reads as the marker naming why; UNKNOWN_PARENT_AGENT_ID is the fallback
    for a failure neither explains.
    """
    try:
        event = HookPayload(payload)
        agent_id = event.agent_id
        if not agent_id:
            return None
        lineage = lineage_repository.read(lineage_root_path, event.session_id)
        if lineage.knows(agent_id):
            parent = lineage.parent_of(agent_id)
            return MAIN_AGENT_ID if parent is None else parent
        if lineage.contradicted(agent_id):
            return PARENT_CLAIM_CONTRADICTED
        return PARENT_CLAIM_NOT_FOUND
    except Exception:
        return UNKNOWN_PARENT_AGENT_ID


def resolve_details(payload, lineage_root_path):
    """The model, effort and name of the agent this hook fired inside.

    Always a lineage_record.Details, any field None when nothing observed it,
    and every failure reading as unobserved. A subagent answers from the
    lineage map — an unpaired edge reads neither model nor name, never a
    sibling's — then for the model from its own transcript, and the main
    thread from its transcript and this very payload. The name falls back to the payload's own agent type either way.
    """
    try:
        event = HookPayload(payload)
        if not event.agent_id:
            return _main_thread_details(event)
        known = lineage_repository.read(
            lineage_root_path, event.session_id).details_of(event.agent_id)
        return lineage_record.Details(
            model=known.model or _own_transcript_model(event),
            effort=effort.settled(event, known.effort),
            name=known.name or event.agent_type)
    except Exception:
        return lineage_record.NOTHING_KNOWN


def _own_transcript_model(event):
    """The model a subagent's own transcript names, for one whose spawn the
    lineage holds no `resolvedModel` of — a workflow's agents above all."""
    return transcript.resolve_subagent(event.transcript_path,
                                       event.agent_id).model


def _main_thread_details(event):
    """What the main thread's own transcript says about it.

    Nothing spawned it, so there is no spawn to read: the model and the name
    come from the transcript, and the turn recorded there stands in when this
    payload carries no effort of its own.
    """
    turn = transcript.resolve(event.transcript_path)
    names = transcript.resolve_names(event.transcript_path)
    return lineage_record.Details(
        model=turn.model,
        effort=effort.settled(event, turn.effort),
        name=names.agent or event.agent_type)


def _nameless(agent_id):
    """What agent_name holds when nothing named the agent: NULL, or the marker.

    The main thread of an ordinary session is nameless as a fact — the same
    shape as a root agent's NULL parent — so it stores NULL. A subagent always
    has at least an agent type on its own payload, so reaching here is a gap
    and is named as one.
    """
    return None if agent_id == MAIN_AGENT_ID else UNKNOWN_AGENT_NAME
