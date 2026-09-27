"""Which release a copy of the code is, read from the plugin manifest at its
root."""

import json
import os

_MANIFEST = os.path.join(".claude-plugin", "plugin.json")
_VERSION_KEY = "version"
_SEPARATOR = "."
_UNNUMBERED = ()


def number(code_root):
    """The release at `code_root` as a tuple of numbers, empty when the copy
    has gone or names none, so that every numbered release outranks it."""
    try:
        with open(os.path.join(code_root, _MANIFEST),
                  encoding="utf-8") as handle:
            version = json.load(handle)[_VERSION_KEY]
        return tuple(int(part) for part in version.split(_SEPARATOR))
    except Exception:
        return _UNNUMBERED
