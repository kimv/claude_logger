"""Watches the log table and prints new rows as they land.

    python3 logger/log_tail.py            # from now on
    python3 logger/log_tail.py --from-start
    python3 logger/log_tail.py --level info   # drop the debug rows

This is how the log is read now. The table holds no formatting, so nothing
prints a log line except this script: it polls for rows it has not seen, hands
each to log_format, and writes the result to stdout, colours and all. The three
lines it prints per row are spelled out in notes/projectOverview.md.

Polling once a second rather than watching the file is deliberate. SQLite
offers no notification a separate process can wait on, and a second is well
inside what a person watching a terminal notices — the alternative, a tighter
loop, would spend far more waking up than it saves.

The starting point is the last row already written, so an already busy log does
not scroll past on startup; --from-start replays the table from the beginning
instead.

A database that does not exist yet is waited for rather than treated as an
error. This script is often started before the session that will write to it.

A database made before one of the `logs` columns added since is said out loud
once, before the first poll. Every read of that table falls back to no rows
while a column it names is missing, so a tailer that stayed silent would look
like a quiet log rather than an unreadable one — schema_age.py, and
notes/features/architecture/todos/readPathMigration.md for why the tailer says
this rather than fixing it.

--level names a floor on log_levels' scale rather than one level to show: the
question a person watching has is "show me this and anything worse", and every
row above the floor still prints. Filtering happens here rather than in the
query, because a filtered row is still a row the tailer has seen — the last id
advances over it, so raising the floor mid-session never replays what was
already skipped.
"""

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import db_option  # noqa: E402
import log_format  # noqa: E402
import log_levels  # noqa: E402
import log_store  # noqa: E402
import schema_age  # noqa: E402

_DEFAULT_INTERVAL_SECONDS = 1.0

# The floor when nobody names one: the quietest level there is, so the default
# is still the whole log. A person who wants the debug rows gone asks for it.
_DEFAULT_LEVEL = log_levels.LogLevel.DEBUG.value


def print_new_entries(db_path, last_id, out=None, level=None):
    """Print everything written after last_id. Returns the new last id.

    Split out from the loop so that it can be driven directly: one call is one
    poll, which is what a test wants and what the loop below does every second.

    A row below `level` is skipped but still counted as seen, so the id this
    returns is the last row read rather than the last row printed.
    """
    out = sys.stdout if out is None else out
    for entry in log_store.read_since(db_path, last_id):
        last_id = entry.id
        if not log_levels.at_least(entry.tag, level):
            continue
        for line in log_format.format_entry(entry):
            print(line, file=out)
    out.flush()
    return last_id


def print_schema_notice(db_path, out=None):
    """Say that this database is too old to read, if it is. Once, at the start.

    Not repeated every poll: the fact does not change until a session writes,
    and a line repeated once a second is the log this script exists to print.
    """
    out = sys.stdout if out is None else out
    notice = schema_age.notice(db_path, log_store.SCHEMA)
    if notice:
        print(notice, file=out)
        out.flush()


def follow(db_path, from_start=False, interval=_DEFAULT_INTERVAL_SECONDS,
           out=None, level=None):
    """Poll until interrupted, printing each row once."""
    print_schema_notice(db_path, out)
    last_id = 0 if from_start else log_store.latest_id(db_path)
    while True:
        last_id = print_new_entries(db_path, last_id, out, level)
        time.sleep(interval)


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(
        description="Print new log rows as they are written.")
    db_option.add_arguments(parser)
    parser.add_argument(
        "--from-start", action="store_true",
        help="print the whole table first, not just what arrives from now on")
    parser.add_argument(
        "--interval", type=float, default=_DEFAULT_INTERVAL_SECONDS,
        help="seconds between polls (default: %(default)s)")
    parser.add_argument(
        "--level", type=str.upper, choices=log_levels.NAMES,
        default=_DEFAULT_LEVEL,
        help="lowest level to print; anything more severe prints too, and a "
             "row tagged with something outside this scale always prints "
             "(default: %(default)s)")
    return parser.parse_args(argv)


def main(argv=None):
    arguments = parse_arguments(argv)
    db_path = arguments.db or db_option.resolve_db_path(
        arguments.env)
    try:
        follow(db_path, arguments.from_start, arguments.interval,
               level=arguments.level)
    except KeyboardInterrupt:
        # Ctrl+C is how this script is meant to end, so it ends quietly.
        print()


if __name__ == "__main__":
    main()
