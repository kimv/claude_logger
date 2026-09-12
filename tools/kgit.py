#!/usr/bin/env python3
"""Stage everything in the working tree and commit it with the given message.

Run it as ``kgit "rewrote wave script"`` from anywhere inside a git repository,
or as a bare ``kgit`` to be asked for the message instead. Either way it prints
``git status`` first, so you can see what ``git add .`` is about to sweep up. A
clean working tree stops it there; otherwise it goes on to do what
``git add . && git commit -m "rewrote wave script"`` does, and
exits with git's own status so a failed stage never reaches the commit. An
empty message stops it before anything is staged.
"""

from __future__ import annotations

import os
import subprocess
import sys

USAGE = 'usage: kgit ["commit message"]'
EMPTY = "empty commit message, nothing was staged or committed"
MESSAGE_PROMPT = "Commit message (leave empty to abort): "
PROMPT = "Press Enter to stage and commit, or Ctrl-C to abort: "
GREEN = "\033[32m"
YELLOW = "\033[33m"
RESET = "\033[0m"


def git(*args: str) -> int:
    """Run a git command with its output going straight to the terminal."""
    return subprocess.run(["git", *args], check=False).returncode


def has_changes() -> bool:
    """Say whether ``git add .`` would find anything to stage."""
    porcelain = subprocess.run(
        ["git", "status", "--porcelain"], check=False, capture_output=True, text=True
    )
    return bool(porcelain.stdout.strip())


def colour_wanted() -> bool:
    """Say whether escape sequences belong on this terminal."""
    return (
        sys.stdin.isatty()
        and sys.stdout.isatty()
        and not os.environ.get("NO_COLOR")
        and os.environ.get("TERM") != "dumb"
    )


def paint(text: str, colour: str) -> str:
    """Wrap text in a colour, or hand it back bare on a terminal that wants none."""
    return colour + text + RESET if colour_wanted() else text


def ask(prompt: str, colour: str = "") -> str | None:
    """Read a line, returning None when the user aborts instead.

    ``colour`` sets an escape sequence over what the user types rather than
    over the prompt, which carries whatever colour ``paint`` already gave it.
    It is written out after the prompt and undone whether the line is answered
    or aborted. The prompt is written here instead of being handed to ``input``
    so that readline never has to measure a prompt with invisible characters
    in it.
    """
    if colour and colour_wanted():
        sys.stdout.write(prompt + colour)
        sys.stdout.flush()
        prompt = ""
    else:
        colour = ""

    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        sys.stderr.write("\naborted\n")
        return None
    finally:
        if colour:
            sys.stdout.write(RESET)
            sys.stdout.flush()


def main(argv: list[str]) -> int:
    """Show the pending changes, settle on a message, then stage and commit."""
    status = git("status")
    if status != 0:
        return status

    # git status has already said the tree is clean; there is nothing to add.
    if not has_changes():
        return 0

    if len(argv) > 1:
        sys.stderr.write(USAGE + "\n")
        return 2

    message = argv[0] if argv else ask(paint(MESSAGE_PROMPT, YELLOW), GREEN)
    if message is None:
        return 130
    if not message.strip():
        sys.stderr.write(EMPTY + "\n")
        return 1

    # A message typed just now is its own confirmation; one passed on the
    # command line was written before git status was on screen.
    if argv and ask(PROMPT) is None:
        return 130

    staged = git("add", ".")
    if staged != 0:
        return staged
    return git("commit", "-m", message)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
