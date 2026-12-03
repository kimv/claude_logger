"""The version `.claude-plugin/plugin.json` states, the one after it, and
writing a new one into that file."""

import re
from pathlib import Path

MANIFEST = Path(".claude-plugin") / "plugin.json"
_VERSION_FIELD = re.compile(r'("version"\s*:\s*")(\d+\.\d+\.\d+)(")')


def current(root):
    """The version the manifest under `root` states."""
    found = _VERSION_FIELD.search((root / MANIFEST).read_text(encoding="utf-8"))
    if found is None:
        raise ValueError(f"no MAJOR.MINOR.PATCH version in {MANIFEST}")
    return found[2]


def bumped(version):
    """`version` with its last number raised by one: 0.4.9 becomes 0.4.10."""
    major, minor, patch = version.split(".")
    return f"{major}.{minor}.{int(patch) + 1}"


def write(root, version):
    """Put `version` into the manifest, leaving every other byte as it was."""
    path = root / MANIFEST
    text = path.read_text(encoding="utf-8")
    path.write_text(
        _VERSION_FIELD.sub(lambda m: m[1] + version + m[3], text, count=1),
        encoding="utf-8")
