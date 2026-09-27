"""The databases of other schema versions, beside the one the panel watches,
that took a write lately: each is where sessions the panel cannot show are
being recorded; per notes/features/telemetry/adrs/versionInFileName.md.
"""

import os
import time
from collections import namedtuple

from panel.repository import schema_version

OtherVersion = namedtuple("OtherVersion", "file_name is_newer")

_WAL_SUFFIX = "-wal"
_SECONDS_PER_MINUTE = 60
_NEVER = 0.0


def being_written(db_path, window_minutes, now=None):
    """Every database beside `db_path` of another version than its name
    states that took a write inside the window, lowest version first, as a
    comparable tuple; none for a name that states no version. `now` is
    seconds since the epoch, for tests."""
    directory, watched = os.path.split(os.path.abspath(db_path))
    version = schema_version.version_of(watched)
    if version is None:
        return ()
    now = time.time() if now is None else now
    since = now - window_minutes * _SECONDS_PER_MINUTE
    return tuple(OtherVersion(name, other > version)
                 for other, name in sorted(_databases(directory))
                 if other != version
                 and _written_at(os.path.join(directory, name)) >= since)


def _databases(directory):
    """(version, file name) of every file in `directory` named as a panel
    database, none when the directory cannot be listed."""
    try:
        with os.scandir(directory) as entries:
            names = [entry.name for entry in entries if entry.is_file()]
    except OSError:
        return []
    return [(schema_version.version_of(name), name) for name in names
            if schema_version.version_of(name) is not None]


def _written_at(path):
    """When the database at `path` last took a write: the later of its own
    change and its write-ahead log's, since a write lands in the log and
    reaches the file at the next checkpoint."""
    return max(_changed_at(path), _changed_at(path + _WAL_SUFFIX))


def _changed_at(path):
    """When the file at `path` last changed, never for one that is missing."""
    try:
        return os.stat(path).st_mtime
    except OSError:
        return _NEVER
