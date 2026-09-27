"""Claude Code's user `settings.json`: read as a dict, and rewritten only
behind a dated copy of what it held."""

import itertools
import json
import os
import shutil
import stat
import time

from panel import atomic_file, claude_config

_FILE_NAME = "settings.json"
_BACKUP_NAME = "settings-{}{}.json"
_STAMP_FORMAT = "%Y%m%dT%H%M%SZ"
_BACKUP_DIR_MODE = 0o700
_BACKUP_MODE = 0o600
_NEW_FILE_MODE = 0o600
_INDENT = 2

_NOT_AN_OBJECT = "{} does not hold a JSON object"


def path():
    """The user settings file, whether or not it exists yet."""
    return claude_config.path(_FILE_NAME)


def read(settings_path):
    """The settings as a dict, empty when there is no file yet; a file that
    does not hold a JSON object raises ValueError, so it is never rewritten."""
    try:
        with open(settings_path, encoding="utf-8") as handle:
            settings = json.load(handle)
    except FileNotFoundError:
        return {}
    if not isinstance(settings, dict):
        raise ValueError(_NOT_AN_OBJECT.format(settings_path))
    return settings


def write(settings_path, settings, backup_dir, now=time.time):
    """`settings` swapped in for the file, behind a copy in `backup_dir` of
    what the file held; returns the copy's path, None when there was no file.
    A settings file that is a link stays one: what it points at is rewritten."""
    target = os.path.realpath(settings_path)
    backup = _back_up(target, backup_dir, now())
    os.makedirs(os.path.dirname(target), exist_ok=True)
    text = json.dumps(settings, indent=_INDENT, ensure_ascii=False) + "\n"
    atomic_file.swap_in(target, text, _mode(target))
    return backup


def _back_up(target, backup_dir, moment):
    """A copy of `target` in `backup_dir`, which only its owner can read since
    settings can hold keys; None when there is nothing to copy."""
    if not os.path.isfile(target):
        return None
    os.makedirs(backup_dir, mode=_BACKUP_DIR_MODE, exist_ok=True)
    stamp = time.strftime(_STAMP_FORMAT, time.gmtime(moment))
    backup = _unused_name(backup_dir, stamp)
    shutil.copy2(target, backup)
    os.chmod(backup, _BACKUP_MODE)
    return backup


def _unused_name(backup_dir, stamp):
    """The first of `settings-<stamp>.json`, `settings-<stamp>-2.json` and so
    on that names no file yet, so no copy ever replaces an earlier one."""
    for number in itertools.count(1):
        suffix = "" if number == 1 else "-{}".format(number)
        name = os.path.join(backup_dir, _BACKUP_NAME.format(stamp, suffix))
        if not os.path.lexists(name):
            return name


def _mode(target):
    """The mode `target` has, or the one a new settings file gets."""
    try:
        return stat.S_IMODE(os.stat(target).st_mode)
    except OSError:
        return _NEW_FILE_MODE
