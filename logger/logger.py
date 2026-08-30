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

    def log(self, row):
        """One log_store.LogRow. Returns whether the row was written.

        The two fields a caller cannot know are filled in here and nowhere
        else: when the line was written, and the tag it takes when the caller
        named none, which is logs.config's default.

        Everything else the caller states, and the store's own docstring is
        what says how. Nothing is translated on the way through: the record
        the caller builds is the record the table takes, which is why there is
        no list of columns in this file to fall out of step with that one.
        """
        return log_store.append(self.db_path, row._replace(
            logged_at=self.time_utils.current_iso(),
            tag=self.default_tag if row.tag is None else row.tag))
