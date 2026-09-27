"""What the settings' `statusLine` entry becomes when the panel is set up or
removed, and the entry kept from before it, which the launcher goes on running;
per notes/features/telemetry/adrs/setupKeepsStatusLine.md."""

import json
import os

from panel import atomic_file, config, launcher, private_folder

KEY = "statusLine"
COMMAND = 'python3 "$HOME/{}/{}"'.format(config.HOME_DIR_NAME,
                                         launcher.STATUS_LINE)

KEEP = "keep"
SKIP = "skip"
CHOICES = (KEEP, SKIP)

REGISTERED = "registered"
KEPT = "registered over one that is kept"
ALREADY = "already feeds the panel"
SKIPPED = "left alone as asked"
NEEDS_A_CHOICE = "needs a choice"
RESTORED = "the kept one put back"
REMOVED = "removed"
NOT_THE_PANELS = "not the panel's"
CHANGES = frozenset({REGISTERED, KEPT, RESTORED, REMOVED})

_TYPE = "type"
_COMMAND_TYPE = "command"
_COMMAND = "command"
_CHECKOUT_SCRIPT = "panel/hook/status_line.py"
_KEPT_MODE = 0o600
_INDENT = 2


def set_up(settings, folder, choice=None):
    """Makes the launcher `settings`' status line, keeping the one it takes
    over from in `folder` when `choice` is KEEP; returns what happened, and
    changes `settings` only for an outcome in CHANGES."""
    entry = settings.get(KEY)
    if feeds_the_panel(entry):
        return ALREADY
    if command_of(entry) is None:
        forget(folder)
        settings[KEY] = registered_over(entry)
        return REGISTERED
    if choice == KEEP:
        keep(folder, entry)
        settings[KEY] = registered_over(entry)
        return KEPT
    return SKIPPED if choice == SKIP else NEEDS_A_CHOICE


def remove(settings, folder):
    """Takes the launcher out of `settings`, putting back the status line kept
    in `folder` when there is one; returns what happened."""
    if not is_the_launcher(settings.get(KEY)):
        return NOT_THE_PANELS
    previous = kept(folder)
    if previous is None:
        del settings[KEY]
        return REMOVED
    settings[KEY] = previous
    return RESTORED


def command_of(entry):
    """The command a `statusLine` entry runs, or None when it runs none."""
    command = entry.get(_COMMAND) if isinstance(entry, dict) else None
    return command if isinstance(command, str) and command.strip() else None


def is_the_launcher(entry):
    """Whether the entry is the one a setup registers."""
    return command_of(entry) == COMMAND


def feeds_the_panel(entry):
    """Whether the entry runs the panel's status line already: the launcher,
    or a checkout's own script named outright."""
    return is_the_launcher(entry) or _CHECKOUT_SCRIPT in (
        command_of(entry) or "")


def registered_over(entry):
    """The entry a setup registers in place of `entry`: the launcher's
    command, under whatever padding and refresh `entry` had set."""
    settings = entry if isinstance(entry, dict) else {}
    return dict(settings, **{_TYPE: _COMMAND_TYPE, _COMMAND: COMMAND})


def keep(folder, entry):
    """Writes `entry` down in `folder` as the status line from before."""
    private_folder.make(folder)
    text = json.dumps(entry, indent=_INDENT, ensure_ascii=False) + "\n"
    atomic_file.swap_in(_kept_path(folder), text, _KEPT_MODE)


def kept(folder):
    """The entry kept in `folder`, or None when none is that runs a command."""
    try:
        with open(_kept_path(folder), encoding="utf-8") as handle:
            entry = json.load(handle)
    except (OSError, ValueError):
        return None
    return entry if command_of(entry) is not None else None


def forget(folder):
    """Removes the entry kept in `folder`, if there is one."""
    try:
        os.unlink(_kept_path(folder))
    except FileNotFoundError:
        return


def _kept_path(folder):
    """The file the launcher reads the kept status line from."""
    return os.path.join(folder, launcher.PREVIOUS_STATUS_LINE_FILE)
