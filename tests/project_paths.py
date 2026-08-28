"""Where this repo's directories are, and how to import the logger package.

These tests sit outside logger/, but they assert on what logger/ wrote, so they
have to import log_store, claude_events and agent_ids. logger.py imports its
neighbours as top level modules, so both logger/ and logger/hook/ go on the
path rather than the repo root — the same insert live_lineage_check.py makes
for the same reason.

Every path is derived from this file's own location, never from the caller's
cwd, so a test behaves the same run from tests/ or from the repo root.
"""

import os
import sys

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(TESTS_DIR)
LOGGER_DIR = os.path.join(REPO_DIR, "logger")
HOOK_DIR = os.path.join(LOGGER_DIR, "hook")

for _directory in (LOGGER_DIR, HOOK_DIR):
    if _directory not in sys.path:
        sys.path.insert(0, _directory)
