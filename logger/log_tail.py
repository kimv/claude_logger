"""Watches the log table and prints new rows as they land.

    python3 logger/log_tail.py            # from now on
    python3 logger/log_tail.py --from-start

This is how the log is read now. The table holds no formatting, so nothing
prints a log line except this script: it polls for rows it has not seen, hands
each to log_format, and writes the result to stdout, colours and all. What it
prints is what the old daily log file held, line for line.

Polling once a second rather than watching the file is deliberate. SQLite
offers no notification a separate process can wait on, and a second is well
inside what a person watching a terminal notices — the alternative, a tighter
loop, would spend far more waking up than it saves.

The starting point is the last row already written, so an already busy log does
not scroll past on startup; --from-start replays the table from the beginning
instead.

A database that does not exist yet is waited for rather than treated as an
error. This script is often started before the session that will write to it.
"""

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import log_format  # noqa: E402
import log_store  # noqa: E402
from logger import LogsConfig  # noqa: E402

_DEFAULT_INTERVAL_SECONDS = 1.0
_DEFAULT_ENV = "dev"
_ENV_CHOICES = (_DEFAULT_ENV, "test")

# Where the unit test suites under logger/ point their own databases; --env
# test lets a person watch those same rows live instead of setting
# CLAUDE_HARNESS_LOGS_ROOT by hand.
_TEST_LOGS_ROOT = "./test_logs"


def resolve_db_path(env):
    """The database --env selects, absent an explicit --db override."""
    if env == "test":
        return LogsConfig(root_path_override=_TEST_LOGS_ROOT).db_path
    return LogsConfig().db_path


def print_new_entries(db_path, last_id, out=None):
    """Print everything written after last_id. Returns the new last id.

    Split out from the loop so that it can be driven directly: one call is one
    poll, which is what a test wants and what the loop below does every second.
    """
    out = sys.stdout if out is None else out
    for entry in log_store.read_since(db_path, last_id):
        for line in log_format.format_entry(entry):
            print(line, file=out)
        last_id = entry.id
    out.flush()
    return last_id


def follow(db_path, from_start=False, interval=_DEFAULT_INTERVAL_SECONDS,
           out=None):
    """Poll until interrupted, printing each row once."""
    last_id = 0 if from_start else log_store.latest_id(db_path)
    while True:
        last_id = print_new_entries(db_path, last_id, out)
        time.sleep(interval)


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(
        description="Print new log rows as they are written.")
    parser.add_argument(
        "--db", default=None,
        help="database to watch (default: resolved from --env)")
    parser.add_argument(
        "--env", choices=_ENV_CHOICES, default=_DEFAULT_ENV,
        help="which database --db defaults to: dev is the one in "
             "logs.config, test is the one the unit tests under logger/ "
             "write to (default: %(default)s)")
    parser.add_argument(
        "--from-start", action="store_true",
        help="print the whole table first, not just what arrives from now on")
    parser.add_argument(
        "--interval", type=float, default=_DEFAULT_INTERVAL_SECONDS,
        help="seconds between polls (default: %(default)s)")
    return parser.parse_args(argv)


def main(argv=None):
    arguments = parse_arguments(argv)
    db_path = arguments.db or resolve_db_path(arguments.env)
    try:
        follow(db_path, arguments.from_start, arguments.interval)
    except KeyboardInterrupt:
        # Ctrl+C is how this script is meant to end, so it ends quietly.
        print()


if __name__ == "__main__":
    main()
