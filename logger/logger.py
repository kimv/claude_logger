"""Writes one log entry per call to the log table.

The logger records facts and nothing else. A call becomes a row in the `logs`
table — a timestamp, three ids, the names of the session and the agent, the
model and effort the agent was running as, a tag, a message, and optionally a
title and a subtitle — with no colours, no
separators and no banner, because none of those are things that happened.
Turning a row back into the line a person reads is log_format.py's job, and
printing it is log_tail.py's.

Where it writes is logs_config.py's — the settings outlived being an attribute
of the thing that uses them, and most callers that read them never write a row.

That is also why nothing here echoes. A caller used to be able to ask for the
line on stdout, which was convenient when the logger both formatted and wrote;
now the formatted line exists only where it is read. Run log_tail.py to watch
the log as it fills. It matters for the hooks too: Claude Code feeds a hook's
stdout into the model's context, so a logger that cannot print is one less way
to spend tokens by accident.
"""

import log_store
import time_utils
from logs_config import LogsConfig


class Logger:
    """Turns a call into a row in the log table."""

    def __init__(self, config: LogsConfig):
        self.db_path = config.db_path
        self.default_tag = config.default_log_tag
        self.time_utils = time_utils

    def log(self, message, sessionId=None, sessionName=None, agentId=None,
            agentName=None, parentAgentId=None, model=None, effort=None,
            tag=None, title=None, subtitle=None, contextTokens=None):
        """One entry. Returns whether the row was written.

        Every id is optional here and stored as NULL when it is missing, which
        is not the same as saying it may be missing: sessionId and agentId are
        mandatory to the caller, and log_format prints their absence as an
        error. parentAgentId is genuinely optional, because a root agent has no
        parent; a parent that should exist but could not be resolved is passed
        in as one of log_values.UNRESOLVED_PARENT_MARKERS — which cause names
        why — so the two never read alike.

        model and effort describe the agent named by agentId, not any agent the
        message happens to be about. Both are optional in the same way: a
        caller with nothing to say about them leaves them NULL, and one logging
        a session event whose model or effort nothing observed passes
        UNKNOWN_MODEL or UNKNOWN_EFFORT.

        sessionName and agentName are those same two agents said in words
        rather than in ids, and follow the same rule: NULL when the caller has
        nothing to say, UNKNOWN_SESSION_NAME or UNKNOWN_AGENT_NAME when a
        session event should have had one and nothing observed it. An agentName
        of NULL is also how the main thread of an ordinary session reads, since
        it has no name to observe in the first place.

        contextTokens is how full the context of the agent in agentId was when
        this line was written, measured rather than estimated. It has no marker
        beside the other four: the column is an integer, and every number a
        reader might use to mean "nothing observed" is also a number an agent
        could genuinely be at. So an unmeasured line stores NULL.
        """
        return log_store.append(
            self.db_path,
            logged_at=self.time_utils.current_iso(),
            tag=self.default_tag if tag is None else tag,
            message=message,
            session_id=sessionId,
            session_name=sessionName,
            agent_id=agentId,
            agent_name=agentName,
            parent_agent_id=parentAgentId,
            model=model,
            effort=effort,
            title=title,
            subtitle=subtitle,
            context_tokens=contextTokens)
