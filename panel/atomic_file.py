"""A file replaced in one step, so that whoever reads it sees what it held or
what it holds now and never half of either."""

import os
import tempfile


def swap_in(path, text, mode):
    """`text` written beside `path` under `mode`, then renamed over it."""
    descriptor, scratch = tempfile.mkstemp(dir=os.path.dirname(path))
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.chmod(scratch, mode)
        os.replace(scratch, path)
    except Exception:
        _discard(scratch)
        raise


def holds(path, text):
    """Whether `path` can be read and already says exactly `text`."""
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read() == text
    except (OSError, ValueError):
        return False


def _discard(path):
    """Removes a scratch file a failed swap left behind."""
    try:
        os.unlink(path)
    except OSError:
        return
