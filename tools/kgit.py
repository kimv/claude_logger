#!/usr/bin/env python3
"""Stage everything in the working tree and commit it with the given message.

Run it as ``kgit "rewrote wave script"`` from anywhere inside a git repository.
It prints ``git status`` and waits for Enter first, so you can see what ``git
add .`` is about to sweep up, then does what ``git add . && git commit -m
"rewrote wave script"`` does, and exits with git's own status so a failed stage
never reaches the commit.
"""

from __future__ import annotations

import subprocess
import sys

USAGE = 'usage: kgit "commit message"'
PROMPT = "Press Enter to stage and commit, or Ctrl-C to abort: "


def git(*args: str) -> int:
    """Run a git command with its output going straight to the terminal."""
    return subprocess.run(["git", *args], check=False).returncode


def confirmed() -> bool:
    """Wait for Enter, returning False when the user aborts instead."""
    try:
        input(PROMPT)
    except (EOFError, KeyboardInterrupt):
        sys.stderr.write("\naborted\n")
        return False
    return True


def main(argv: list[str]) -> int:
    """Show the pending changes, confirm them, then stage and commit."""
    status = git("status")
    if status != 0:
        return status

    if len(argv) != 1 or not argv[0].strip():
        sys.stderr.write(USAGE + "\n")
        return 2

    if not confirmed():
        return 130

    staged = git("add", ".")
    if staged != 0:
        return staged
    return git("commit", "-m", argv[0])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
