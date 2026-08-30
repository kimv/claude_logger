"""Who a log row came from: the seven identity columns, settled in one place.

Every row in `logs` says which session, which agent, which parent, what the
agent was called, what the session was called, and what model and effort it was
running as. Three separate hooks write rows — the event logger, the commit
guardrail, and the session-start hook that logs a loaded skill — and each of
them was assembling those seven by hand.

Assembling them by hand meant the three could disagree, and they did. All three
resolved the ids the same way, and then: one marked a nameless agent and an
unnamed session, one marked the session but wrote a raw name for the agent, and
one sent neither name column at all, so its rows read as though the writer had
nothing to say about either. Nobody chose that. It is what three copies of a
rule become.

[[sessionAgentNameColumns]] is the rule, and it is now written once, here.
`session_name` is UNKNOWN_SESSION_NAME when nothing has named the session yet,
because a session that has no name will get one. `agent_name` is NULL for the
main thread of an ordinary session — nameless as a fact rather than as a gap,
the same shape as a root agent's NULL parent — and UNKNOWN_AGENT_NAME for a
subagent nothing named, which is a genuine gap because a subagent always has at
least an agent type to be called by.

`columns` hands the seven over keyed the way the `logs` table names them, so a
caller drops the bundle into a LogRow rather than restating it. What a row says
beyond identity — its message, tag, title, subtitle, and how full the context
was — is the caller's own and is not in here.
"""

import agent_ids
from hook_payload import HookPayload
from log_values import (MAIN_AGENT_ID, UNKNOWN_AGENT_NAME, UNKNOWN_EFFORT,
                        UNKNOWN_MODEL, UNKNOWN_SESSION_NAME)


class AgentOrigin:
    """The seven identity columns of one log row, already marked."""

    def __init__(self, session_id, session_name, agent_id, agent_name,
                 parent_agent_id, model, effort):
        """Each one as it will be stored — no fallback is left to the caller."""
        self.session_id = session_id
        self.session_name = session_name
        self.agent_id = agent_id
        self.agent_name = agent_name
        self.parent_agent_id = parent_agent_id
        self.model = model
        self.effort = effort

    @classmethod
    def of(cls, payload, lineage_root_path):
        """What the payload, the lineage map and the transcript say together."""
        details = agent_ids.resolve_details(payload, lineage_root_path)
        agent_id = agent_ids.resolve_agent_id(payload)
        return cls(
            session_id=HookPayload(payload).session_id,
            session_name=(agent_ids.resolve_session_name(payload)
                          or UNKNOWN_SESSION_NAME),
            agent_id=agent_id,
            agent_name=details.name or _nameless(agent_id),
            parent_agent_id=agent_ids.resolve_parent_agent_id(
                payload, lineage_root_path),
            model=details.model or UNKNOWN_MODEL,
            effort=details.effort or UNKNOWN_EFFORT)

    @property
    def columns(self):
        """The seven, keyed as the `logs` table names them."""
        return {"session_id": self.session_id,
                "session_name": self.session_name,
                "agent_id": self.agent_id,
                "agent_name": self.agent_name,
                "parent_agent_id": self.parent_agent_id,
                "model": self.model,
                "effort": self.effort}


def _nameless(agent_id):
    """What agent_name holds when nothing named the agent: NULL, or the marker.

    The main thread of an ordinary session is nameless as a fact rather than as
    a gap — nothing in Claude Code gives it a name unless the session was
    started with `--agent` — so it stores NULL, which log_format prints as a
    quiet null. A subagent always has at least an agent type on its own
    payload, so reaching here means the payload said neither, which is a gap
    and is named as one.
    """
    return None if agent_id == MAIN_AGENT_ID else UNKNOWN_AGENT_NAME
