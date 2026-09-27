#!/usr/bin/env python3
"""The way in from the per-user folder: hands over to whichever copy of the
code a session last ran.

panel/hook/launcher_install.py copies this file into that folder once under
each of NAMES, and it runs from there, so it imports nothing from the package.
The name it is run under picks the script it hands over to; why, per
notes/features/telemetry/adrs/launcherFollowsCode.md. Under the status line's
name it first prints what the status line kept from before the panel's prints,
per notes/features/telemetry/adrs/setupKeepsStatusLine.md.
"""

import io
import json
import os
import runpy
import subprocess
import sys

CODE_ROOT_FILE = "code_root"
PREVIOUS_STATUS_LINE_FILE = "previous_status_line.json"
PANEL = "panel.py"
STATUS_LINE = "status_line.py"

_SCRIPTS = {PANEL: os.path.join("panel", "panel.py"),
            STATUS_LINE: os.path.join("panel", "hook", "status_line.py")}
NAMES = tuple(_SCRIPTS)

_COMMAND = "command"
_PREVIOUS_TIMEOUT_SECONDS = 5

_NOT_READY = ("claude-panel: no Claude Code session has run since the plugin "
              "was installed or updated. Start one, then run this again.")
_PREVIOUS_FAILED = "claude-panel: the status line kept from before failed: {}"


def script_for(launcher_path):
    """The script the launcher at `launcher_path` hands over to, or None when
    its folder points at no copy of the code still holding that script."""
    real = os.path.realpath(launcher_path)
    relative = _SCRIPTS.get(os.path.basename(real))
    root = code_root(os.path.dirname(real))
    if relative is None or root is None:
        return None
    script = os.path.join(root, relative)
    return script if os.path.isfile(script) else None


def code_root(folder):
    """The root the folder's pointer names, or None with no pointer to read."""
    try:
        with open(os.path.join(folder, CODE_ROOT_FILE),
                  encoding="utf-8") as handle:
            return handle.read().strip() or None
    except OSError:
        return None


def previous_command(folder):
    """The command of the status line kept in `folder` from before the
    panel's, or None when none is kept that names one."""
    try:
        with open(os.path.join(folder, PREVIOUS_STATUS_LINE_FILE),
                  encoding="utf-8") as handle:
            command = json.load(handle).get(_COMMAND)
    except (OSError, ValueError, AttributeError):
        return None
    return command if isinstance(command, str) and command.strip() else None


def previous_output(folder, payload):
    """What the status line kept in `folder` prints when handed `payload`,
    nothing when none is kept."""
    command = previous_command(folder)
    if command is None:
        return b""
    ran = subprocess.run(command, shell=True, input=payload,
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                         timeout=_PREVIOUS_TIMEOUT_SECONDS)
    return ran.stdout


def _relay_status_line(folder):
    """Takes the payload off stdin, prints what the status line kept from
    before prints for it, and leaves the payload on stdin for the script
    about to run; a kept status line that fails costs the panel nothing."""
    payload = b""
    try:
        payload = sys.stdin.buffer.read()
        sys.stdout.buffer.write(previous_output(folder, payload))
        sys.stdout.flush()
    except Exception as error:
        print(_PREVIOUS_FAILED.format(error), file=sys.stderr)
    sys.stdin = io.TextIOWrapper(io.BytesIO(payload), encoding="utf-8")


def _leave_the_import_path(launcher_path):
    """Takes the launcher's own folder off sys.path, where a launcher named
    `panel.py` would answer `import panel` ahead of the package."""
    folders = {os.path.dirname(os.path.abspath(launcher_path)),
               os.path.dirname(os.path.realpath(launcher_path))}
    sys.path[:] = [entry for entry in sys.path
                   if os.path.abspath(entry or os.curdir) not in folders]


def main():
    """Hand over to the script. With none to hand over to, the panel says why
    and the status line stays silent."""
    real = os.path.realpath(__file__)
    is_status_line = os.path.basename(real) == STATUS_LINE
    if is_status_line:
        _relay_status_line(os.path.dirname(real))
    script = script_for(real)
    if script is None:
        sys.exit(0 if is_status_line else _NOT_READY)
    _leave_the_import_path(__file__)
    sys.argv[0] = script
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main()
