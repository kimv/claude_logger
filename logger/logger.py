"""Writes one log entry per call to the log table.

The logger records facts and nothing else. A call becomes a row in the `logs`
table — a timestamp, three ids, the names of the session and the agent, the
model and effort the agent was running as, a tag, a message, and optionally a
title and a subtitle — with no colours, no
separators and no banner, because none of those are things that happened.
Turning a row back into the line a person reads is log_format.py's job, and
printing it is log_tail.py's.

That is also why nothing here echoes. A caller used to be able to ask for the
line on stdout, which was convenient when the logger both formatted and wrote;
now the formatted line exists only where it is read. Run log_tail.py to watch
the log as it fills. It matters for the hooks too: Claude Code feeds a hook's
stdout into the model's context, so a logger that cannot print is one less way
to spend tokens by accident.

UNKNOWN_PARENT_AGENT_ID, PARENT_CLAIM_NOT_FOUND, PARENT_CLAIM_CONTRADICTED,
UNKNOWN_MODEL, UNKNOWN_EFFORT, UNKNOWN_SESSION_NAME, UNKNOWN_AGENT_NAME and
MAIN_AGENT_ID are re-exported here because callers reach for them alongside
Logger — they are defined in log_store.py, which owns what goes in the columns.
"""

import configparser
import os

import log_store
import time_utils
from log_store import MAIN_AGENT_ID  # noqa: F401  (re-exported)
from log_store import PARENT_CLAIM_CONTRADICTED  # noqa: F401  (re-exported)
from log_store import PARENT_CLAIM_NOT_FOUND  # noqa: F401  (re-exported)
from log_store import UNKNOWN_AGENT_NAME  # noqa: F401  (re-exported)
from log_store import UNKNOWN_EFFORT  # noqa: F401  (re-exported)
from log_store import UNKNOWN_MODEL  # noqa: F401  (re-exported)
from log_store import UNKNOWN_PARENT_AGENT_ID  # noqa: F401  (re-exported)
from log_store import UNKNOWN_SESSION_NAME  # noqa: F401  (re-exported)

_CONFIG_SECTION = "logs"
_DEFAULT_CONFIG_FILE = "logs.config"
_LINEAGE_ROOT_KEY = "lineage_root_path"
_DEFAULT_LINEAGE_ROOT = "./lineage"

# Set by a test that drives the hook as a real subprocess: it cannot pass
# arguments in, and it must not write into the roots a live session uses.
_LOGS_ROOT_ENV = "CLAUDE_HARNESS_LOGS_ROOT"
_LINEAGE_ROOT_ENV = "CLAUDE_HARNESS_LINEAGE_ROOT"


class LogsConfig:
    """Reads logs.config and resolves the full path of the database file.

    Relative paths in the config are resolved against the directory holding
    logs.config, so behaviour does not depend on the caller's cwd.

    db_name_override names a different database inside the same root and is
    used by the tests, which need one of their own so that rows from one test
    never turn up in another's read.

    There are two roots. logs_root_path holds the database; lineage_root_path
    holds the per session record of which agent spawned which, which the hook
    keeps so a line can name a parent agent. Each can be overridden by argument
    or, for a hook running as a subprocess that cannot be passed one, by an
    environment variable.
    """

    def __init__(self, config_path=None, db_name_override=None,
                 root_path_override=None, lineage_root_override=None):
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.config_path = config_path or os.path.join(
            self.base_dir, _DEFAULT_CONFIG_FILE)

        parser = configparser.ConfigParser()
        if not parser.read(self.config_path):
            raise FileNotFoundError(
                "Could not read config file: {}".format(self.config_path))
        section = parser[_CONFIG_SECTION]

        self.default_db_file_name = section["default_db_file_name"]
        self.default_log_tag = section["default_log_tag"]
        self.logs_root_path = self._resolve(
            root_path_override
            or os.environ.get(_LOGS_ROOT_ENV)
            or section["logs_root_path"])
        self.lineage_root_path = self._resolve(
            lineage_root_override
            or os.environ.get(_LINEAGE_ROOT_ENV)
            or section.get(_LINEAGE_ROOT_KEY, _DEFAULT_LINEAGE_ROOT))

        self.db_path = os.path.join(
            self.logs_root_path, db_name_override or self.default_db_file_name)

    def _resolve(self, path):
        if os.path.isabs(path):
            return path
        return os.path.normpath(os.path.join(self.base_dir, path))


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
        in as one of log_store.UNRESOLVED_PARENT_MARKERS — which cause names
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
