"""Entry point for the child panel/hook/status_line.py starts to ask a
headless Claude Code for its `/usage` body and store its windows: an ask takes
about a second, and Claude Code cancels a status line command that is still
running when the next update arrives.

Its one argument is the session the readings are stored under. Nothing reads
what it prints or how it exits, so a failure is dropped without a word.
"""

import os
import sys

_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from panel.hook import model_limits, status_line


def ask(session_id):
    """The body's windows asked for and written under `session_id`, marked
    asked; returns how many landed."""
    return status_line.record(model_limits.payload(session_id), asked=True)


def main(arguments):
    """The session id on the command line to rows; a failure in the ask is
    dropped, and the exit is 0."""
    try:
        ask(arguments[0] if arguments else None)
    except Exception:
        pass
    sys.exit(0)


if __name__ == "__main__":
    main(sys.argv[1:])
