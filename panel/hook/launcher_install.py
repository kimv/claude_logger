"""Keeps the per-user folder pointing at this copy of the code: the launcher
copied in, and beside it the file naming this copy's root.

Run when a session starts, because an installed plugin's root moves on every
update and a terminal has no other way to find it; per
notes/features/telemetry/adrs/launcherFollowsCode.md.
"""

import os
import tempfile

from panel import config, launcher, release

_CODE_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_POINTER_MODE = 0o644
_LAUNCHER_MODE = 0o755


def install(folder=None, code_root=_CODE_ROOT):
    """Point `folder`, the per-user one unless given, at `code_root`, unless
    it points at a later release already; returns whether it points at
    `code_root` now, and never raises."""
    try:
        folder = config.home_path() if folder is None else folder
        if _points_at_a_later_release(folder, code_root):
            return False
        os.makedirs(folder, exist_ok=True)
        _keep(os.path.join(folder, launcher.CODE_ROOT_FILE),
              code_root + "\n", _POINTER_MODE)
        _keep(os.path.join(folder, launcher.PANEL),
              _launcher_source(), _LAUNCHER_MODE)
        return True
    except Exception:
        return False


def _points_at_a_later_release(folder, code_root):
    """Whether the copy the folder names outranks `code_root`: a session
    still running the release before an update must not take the folder
    back. A copy that has gone outranks nothing."""
    named = launcher.code_root(folder)
    if named is None:
        return False
    return release.number(named) > release.number(code_root)


def _launcher_source():
    """The launcher as this copy of the code ships it."""
    with open(launcher.__file__, encoding="utf-8") as handle:
        return handle.read()


def _keep(path, text, mode):
    """`path` holding `text`, rewritten only when it holds anything else."""
    if _holds(path, text):
        return
    _swap_in(path, text, mode)


def _holds(path, text):
    """Whether `path` can be read and already says exactly `text`."""
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read() == text
    except (OSError, ValueError):
        return False


def _swap_in(path, text, mode):
    """`text` written beside `path` and renamed over it, so a reader sees the
    old file or the new one and never half of either."""
    descriptor, scratch = tempfile.mkstemp(dir=os.path.dirname(path))
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.chmod(scratch, mode)
        os.replace(scratch, path)
    except Exception:
        _discard(scratch)
        raise


def _discard(path):
    """Removes a scratch file a failed swap left behind."""
    try:
        os.unlink(path)
    except OSError:
        return
