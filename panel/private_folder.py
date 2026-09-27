"""Makes a directory the panel keeps something in, for the account that owns
it alone; per notes/features/telemetry/adrs/ownerOnlyFolder.md.

Every directory missing on the way to it is made the same, and one that is
there already keeps the mode it has.
"""

import os

MODE = 0o700


def make(path):
    """The directory `path` there, made with each directory missing above it;
    a `path` that is there and is no directory raises FileExistsError."""
    for missing in reversed(_missing(os.path.abspath(path))):
        _make(missing)


def _missing(path):
    """`path` and each directory above it that is not there, deepest first."""
    missing = []
    while not os.path.isdir(path):
        missing.append(path)
        path = os.path.dirname(path)
    return missing


def _make(path):
    """One directory under MODE; another process making it first is no
    failure."""
    try:
        os.mkdir(path, MODE)
    except FileExistsError:
        if not os.path.isdir(path):
            raise
