"""Where Claude Code keeps its own files: `~/.claude`, `CLAUDE_CONFIG_DIR`
overriding."""

import os

CONFIG_DIR_ENV = "CLAUDE_CONFIG_DIR"

_DEFAULT_DIR = os.path.join("~", ".claude")


def path(name):
    """The file called `name` in Claude Code's config directory, absolute."""
    directory = os.environ.get(CONFIG_DIR_ENV) or _DEFAULT_DIR
    return os.path.join(os.path.expanduser(directory), name)
