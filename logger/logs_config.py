"""Where the logger writes, read out of logs.config as absolute paths.

Six of the modules that reach for LogsConfig never write a row, so the settings
live apart from the Logger that used to hold them. Two roots come out of here:
logs_root_path holds the database, and lineage_root_path holds the per session
record of which agent spawned which, which the hook keeps so a line can name a
parent agent.

Relative paths in the config are resolved against this file's own directory, so
they follow the logger rather than the caller's cwd. That is why this module
belongs inside logger/ beside logs.config, and not somewhere tidier.

default_log_tag is not checked against log_levels.LogLevel and is not meant to
be — see notes/features/logger/adrs/defaultLogTagUnvalidated.md.
"""

import configparser
import os

_CONFIG_SECTION = "logs"
_DEFAULT_CONFIG_FILE = "logs.config"
_LINEAGE_ROOT_KEY = "lineage_root_path"
_DEFAULT_LINEAGE_ROOT = "./lineage"

# Read by a hook running as a subprocess, which cannot be passed an argument
# and must not write into the roots a live session uses. Public because the two
# harnesses that set them for a child process — tests/claude_runner.py and
# hook/live_lineage_check.py — spelled the literals out again to do it.
LOGS_ROOT_ENV = "CLAUDE_HARNESS_LOGS_ROOT"
LINEAGE_ROOT_ENV = "CLAUDE_HARNESS_LINEAGE_ROOT"


class LogsConfig:
    """Reads logs.config and resolves the full path of the database file.

    db_name_override names a different database inside the same root and is
    used by the tests, which need one of their own so that rows from one test
    never turn up in another's read. Either root can be overridden by argument
    or, for a hook that cannot be passed one, by its environment variable
    above.
    """

    def __init__(self, config_path=None, db_name_override=None,
                 root_path_override=None, lineage_root_override=None):
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.config_path = config_path or os.path.join(
            self.base_dir, _DEFAULT_CONFIG_FILE)
        section = self._section()
        self.default_db_file_name = section["default_db_file_name"]
        self.default_log_tag = section["default_log_tag"]
        self.logs_root_path = self._resolve(
            root_path_override or os.environ.get(LOGS_ROOT_ENV)
            or section["logs_root_path"])
        self.lineage_root_path = self._resolve(
            lineage_root_override or os.environ.get(LINEAGE_ROOT_ENV)
            or section.get(_LINEAGE_ROOT_KEY, _DEFAULT_LINEAGE_ROOT))
        self.db_path = os.path.join(
            self.logs_root_path, db_name_override or self.default_db_file_name)

    def _section(self):
        """The [logs] settings, and the one place reading them can fail."""
        parser = configparser.ConfigParser()
        if not parser.read(self.config_path):
            raise FileNotFoundError(
                "Could not read config file: {}".format(self.config_path))
        return parser[_CONFIG_SECTION]

    def _resolve(self, path):
        if os.path.isabs(path):
            return path
        return os.path.normpath(os.path.join(self.base_dir, path))
