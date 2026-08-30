#!/usr/bin/env python3
"""Stage everything in the working tree and commit it with a generated subject.

The subject names the files that changed: ``Updated [a.py, b.py, c.py]``, and
``Updated [a.py, b.py, c.py, ...]`` once there are more than three. Run it as
``kgit`` from anywhere inside a git repository.
"""

from __future__ import annotations

import subprocess
import sys

NAMED_FILES = 3


def git(*args: str) -> str:
    """Run a git command, returning its stdout. Exits on failure."""
    result = subprocess.run(
        ["git", *args], capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        sys.stderr.write(result.stderr or f"git {' '.join(args)} failed\n")
        raise SystemExit(result.returncode)
    return result.stdout


def commit_subject(paths: list[str]) -> str:
    """The commit subject for the given repo-relative paths."""
    named = ", ".join(paths[:NAMED_FILES])
    if len(paths) > NAMED_FILES:
        named += ", ..."
    return f"Updated [{named}]"


def main() -> int:
    git("rev-parse", "--show-toplevel")
    git("add", ".")

    staged = [line for line in git("diff", "--cached", "--name-only").splitlines() if line]
    if not staged:
        print("Nothing to commit.")
        return 0

    subject = commit_subject(staged)
    sys.stdout.write(git("commit", "-m", subject))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
