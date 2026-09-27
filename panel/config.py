"""Where the panel's database and lineage sidecars live, env vars overriding.

A copy of the package that keeps a `db` directory beside this file keeps its
data there; any other copy keeps it in the per-user folder, per
notes/features/telemetry/adrs/perUserDataFolder.md. A relative override
resolves against this package's directory rather than the caller's cwd.
"""

import os

from panel.repository import schema_version

LOGS_ROOT_ENV = "CLAUDE_HARNESS_LOGS_ROOT"
LINEAGE_ROOT_ENV = "CLAUDE_HARNESS_LINEAGE_ROOT"

HOME_DIR_NAME = ".claude-panel"

_PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
_DEFAULT_DB_DIR = "db"
_DEFAULT_LINEAGE_DIR = "lineage"


def home_path():
    """The per-user folder every copy of the panel on this machine shares."""
    return os.path.join(os.path.expanduser("~"), HOME_DIR_NAME)


def data_root_path():
    """The folder the default `db` and `lineage` directories sit in: this
    package's when it already keeps a `db`, the per-user folder otherwise."""
    if os.path.isdir(os.path.join(_PACKAGE_DIR, _DEFAULT_DB_DIR)):
        return _PACKAGE_DIR
    return home_path()


def logs_root_path():
    """The directory holding the database, absolute."""
    return _root(LOGS_ROOT_ENV, _DEFAULT_DB_DIR)


def db_path():
    """The database file inside logs_root_path, absolute, named for the
    version of the tables this copy of the package declares."""
    return os.path.join(logs_root_path(),
                        schema_version.file_name(schema_version.VERSION))


def lineage_root_path():
    """The directory holding per-session lineage sidecars, absolute."""
    return _root(LINEAGE_ROOT_ENV, _DEFAULT_LINEAGE_DIR)


def _root(override_env, default_dir):
    """The override the environment names, or `default_dir` in the data root."""
    override = os.environ.get(override_env)
    if override:
        return _resolved(override)
    return os.path.join(data_root_path(), default_dir)


def _resolved(path):
    """`path` absolute as given, or resolved against the package directory."""
    if os.path.isabs(path):
        return path
    return os.path.normpath(os.path.join(_PACKAGE_DIR, path))
