"""The version of the shape the declared tables have, and the database file
name that states it; per notes/features/telemetry/adrs/versionInFileName.md.

Every hook run imports this through panel/config.py, so it imports nothing.
"""

VERSION = 1

_FIRST = 1
_FIRST_NAME = "panel.db"
_PREFIX = "panel-v"
_SUFFIX = ".db"


def file_name(version):
    """The database file of `version`: the first keeps the name the database
    had before versions were counted, every later one states its number."""
    if version == _FIRST:
        return _FIRST_NAME
    return "{}{}{}".format(_PREFIX, version, _SUFFIX)


def version_of(name):
    """The version the file name `name` states, None for a name file_name
    gives no version."""
    if name == _FIRST_NAME:
        return _FIRST
    if not (name.startswith(_PREFIX) and name.endswith(_SUFFIX)):
        return None
    digits = name[len(_PREFIX):len(name) - len(_SUFFIX)]
    return int(digits) if _is_a_later_version(digits) else None


def _is_a_later_version(digits):
    """Whether `digits` is a version after the first as file_name writes one:
    ASCII digits with no zero in front."""
    if not (digits.isascii() and digits.isdigit()):
        return False
    return not digits.startswith("0") and int(digits) > _FIRST
