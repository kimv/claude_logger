#!/usr/bin/env python3
"""The way in from the per-user folder: hands over to whichever copy of the
code a session last ran.

panel/hook/launcher_install.py copies this file into that folder, and it runs
from there, so it imports nothing from the package. The name it is run under
picks the script it hands over to; why, per
notes/features/telemetry/adrs/launcherFollowsCode.md.
"""

import os
import runpy
import sys

CODE_ROOT_FILE = "code_root"
PANEL = "panel.py"

_SCRIPTS = {PANEL: os.path.join("panel", "panel.py")}

_NOT_READY = ("claude-panel: no Claude Code session has run since the plugin "
              "was installed or updated. Start one, then run this again.")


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


def _leave_the_import_path(launcher_path):
    """Takes the launcher's own folder off sys.path, where a launcher named
    `panel.py` would answer `import panel` ahead of the package."""
    folders = {os.path.dirname(os.path.abspath(launcher_path)),
               os.path.dirname(os.path.realpath(launcher_path))}
    sys.path[:] = [entry for entry in sys.path
                   if os.path.abspath(entry or os.curdir) not in folders]


def main():
    """Hand over to the script, or say why there is none to hand over to."""
    script = script_for(__file__)
    if script is None:
        sys.exit(_NOT_READY)
    _leave_the_import_path(__file__)
    sys.argv[0] = script
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main()
