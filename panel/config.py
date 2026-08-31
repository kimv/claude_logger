"""Where the panel's database and lineage sidecars live, env vars overriding.

Relative paths resolve against this package's directory, so they follow the
panel rather than the caller's cwd.
"""

import os

LOGS_ROOT_ENV = "CLAUDE_HARNESS_LOGS_ROOT"
LINEAGE_ROOT_ENV = "CLAUDE_HARNESS_LINEAGE_ROOT"

_PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
_DEFAULT_DB_DIR = "db"
_DB_FILE_NAME = "panel.db"
_DEFAULT_LINEAGE_DIR = "lineage"


def logs_root_path():
    """The directory holding the database, absolute."""
    return _resolved(os.environ.get(LOGS_ROOT_ENV) or _DEFAULT_DB_DIR)


def db_path():
    """The database file inside logs_root_path, absolute."""
    return os.path.join(logs_root_path(), _DB_FILE_NAME)


def lineage_root_path():
    """The directory holding per-session lineage sidecars, absolute."""
    return _resolved(os.environ.get(LINEAGE_ROOT_ENV) or _DEFAULT_LINEAGE_DIR)


def _resolved(path):
    """`path` absolute as given, or resolved against the package directory."""
    if os.path.isabs(path):
        return path
    return os.path.normpath(os.path.join(_PACKAGE_DIR, path))
