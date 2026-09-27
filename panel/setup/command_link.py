"""The `claude-panel` command: a link to the panel's launcher in
`~/.local/bin`, made only when a shell already looks there."""

import os

NAME = "claude-panel"

LINKED = "linked"
NOT_ON_PATH = "its directory is not on the PATH"
TAKEN = "the name is something else's"

_BIN_DIR = os.path.join("~", ".local", "bin")
_PATH_ENV = "PATH"


def path():
    """Where the command's link goes, whether or not it is there."""
    return os.path.join(os.path.expanduser(_BIN_DIR), NAME)


def link(launcher_path):
    """Links the command to `launcher_path`; returns LINKED, or why not: a
    name already taken is left to whoever took it."""
    if not _on_the_path(os.path.dirname(path())):
        return NOT_ON_PATH
    if _links_to(launcher_path):
        return LINKED
    if os.path.lexists(path()):
        return TAKEN
    os.makedirs(os.path.dirname(path()), exist_ok=True)
    os.symlink(launcher_path, path())
    return LINKED


def unlink(launcher_path):
    """Removes the command's link when it is the one to `launcher_path`;
    returns whether it was."""
    if not _links_to(launcher_path):
        return False
    os.unlink(path())
    return True


def _links_to(launcher_path):
    """Whether the command is a link, and one to `launcher_path`."""
    return os.path.islink(path()) and os.readlink(path()) == launcher_path


def _on_the_path(directory):
    """Whether a shell started from this environment looks in `directory`."""
    entries = os.environ.get(_PATH_ENV, "").split(os.pathsep)
    return os.path.realpath(directory) in {
        os.path.realpath(os.path.expanduser(entry))
        for entry in entries if entry}
