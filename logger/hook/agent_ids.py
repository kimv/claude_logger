"""The three agent ids a log line carries, and what the lineage says about them.

Claude Code sends `agent_id` in a hook payload only from inside a subagent, so
its absence is what identifies the main thread, which is logged as
`---MAIN AGENT---`.

No payload names a parent, so the parent comes from a lineage map this project
records itself while the session runs. Recording it is agent_spawns.py, which
watches the events that expose an edge; this module only reads the map back.
Neither imports the other: what they share is lineage_store.py, which holds the
map, and lineage_record.py, which holds the words it is written in.

An agent the map does not know resolves to one of two markers naming why,
rather than to a guess: `PARENT_CLAIM_CONTRADICTED` when SubagentStart did
claim a spawn but a later tool result proved that claim wrong,
`PARENT_CLAIM_NOT_FOUND` when it never had anything to claim in the first
place — including every subagent Claude Code starts internally, which no
registerable hook ever sees spawn. Either way the gap must stay
distinguishable from a genuine root's null, so it is never filled with a guess.

No payload about a subagent says what model it runs at either — a
`SubagentStart` carries an id and an agent type and nothing else — so that
comes from the same map: the `Agent` call names what it asked for, and the tool
result later names what Claude Code resolved, which is a full model id and is
right even when the call named none. Effort is its own question with its own
module, agent_effort.py, because it is written by one half of the lineage and
read by the other.

The main thread is the one agent the map cannot answer for, because nothing
spawned it. Its effort is on its own payloads, wherever Claude Code sends one:
`PreToolUse` and `Stop` carry it, `SessionStart` and `SessionEnd` do not. Its
model is on no payload at all. Both come from its transcript instead, which is
what answers the events that carry no effort of their own — see transcript.py.

## The two names

Neither the session's name nor the agent's is on a payload in any form this
project can rely on, so both are read the same way the model is: from wherever
Claude Code does write them down. The evidence is
[[namesNotOnPayload]]; the short of it is three sources.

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

import agent_effort
import lineage_record
import lineage_store
import transcript
from hook_payload import HookPayload
from log_values import (MAIN_AGENT_ID, PARENT_CLAIM_CONTRADICTED,
                        PARENT_CLAIM_NOT_FOUND, UNKNOWN_PARENT_AGENT_ID)


def resolve_agent_id(payload):
    """The subagent a hook fired inside, or the main thread's label."""
    return HookPayload(payload).agent_id or MAIN_AGENT_ID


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
        event = HookPayload(payload)
        if isinstance(event.session_title, str) and event.session_title:
            return event.session_title
        return transcript.resolve_names(event.transcript_path).session
    except Exception:
        return None


def resolve_parent_agent_id(payload, lineage_root_path):
    """The agent that spawned the one this hook fired inside.

    None for the main thread, which is a root and has no parent. For a subagent
    it is whatever the lineage map holds, with a null parent — the main thread
    spawned it — read back as the main thread's label. An agent the map does
    not know reads as one of the two markers naming why.
    UNKNOWN_PARENT_AGENT_ID is the fallback for a failure neither explains.
    """
    try:
        event = HookPayload(payload)
        agent_id = event.agent_id
        if not agent_id:
            return None

        lineage = lineage_store.read(lineage_root_path, event.session_id)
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

    Always a lineage_record.Details, with any field None when nothing observed
    it, so that the caller has one shape to spell gaps out of. Every failure
    reads as unobserved rather than raising, the same as everything else the
    lineage answers.

    The two agents are answered from different places. For a subagent the map
    holds the model and the name, from the spawn that started it, and the
    effort from its own stop. For the main thread there is no spawn to read, so
    the model and the name come from its transcript and the effort from this
    very payload. Which of the three things that could say the effort wins is
    agent_effort.py's, and is the same rule for both.

    The name falls back to the payload's own agent type, which is the last
    thing either agent can be called: a subagent that was spawned without a
    name is known by its type, and so is the main thread of a session started
    with `--agent`. An ordinary main thread has neither and stays None.
    """
    try:
        event = HookPayload(payload)
        if not event.agent_id:
            return _main_thread_details(event)

        known = lineage_store.read(
            lineage_root_path, event.session_id).details_of(event.agent_id)
        return lineage_record.Details(
            model=known.model,
            effort=agent_effort.settled(event, known.effort),
            name=known.name or event.agent_type)
    except Exception:
        return lineage_record.NOTHING_KNOWN


def _main_thread_details(event):
    """What the main thread's own transcript says about it.

    Nothing spawned it, so there is no spawn to read: its model and its name
    come from the transcript, and the turn recorded there stands in for the
    lineage map when this payload carries no effort of its own.
    """
    turn = transcript.resolve(event.transcript_path)
    names = transcript.resolve_names(event.transcript_path)
    return lineage_record.Details(
        model=turn.model,
        effort=agent_effort.settled(event, turn.effort),
        name=names.agent or event.agent_type)
