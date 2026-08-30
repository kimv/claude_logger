"""Watches the file_reads table and prints file reads as they land.

    python3 logger/file_read_tail.py
    python3 logger/file_read_tail.py <session id>
    python3 logger/file_read_tail.py <session id> --from-start
    python3 logger/file_read_tail.py --main-only

The same shape as log_tail.py — poll once a second, print what has not been
seen, start from the end of the table unless asked to replay it — over the
other table in the same database. Polling once a second rather than watching
the file is deliberate for the same reason it is there: SQLite offers no
notification a separate process can wait on, and a second is well inside what a
person watching a terminal notices.

Where this differs is what a row looks like on the way out. A log entry is
three lines with colours, because a log is read for its shape; a read is a row
of values, because it is read for its numbers. So a row prints as its fields
joined by " | " and nothing else: no colour, no banner, no indent, nothing that
has to be stripped before the output goes into a spreadsheet or through `cut`.

    <read at> | <session id> | <agent id> | <tool> | <file>
              | <sonnet tokens> | <opus tokens>

Naming a session is optional. With no session named the tail shows every
session in the table, and those rows interleave, so the session id is a column
of its own rather than something the argument leaves implied. The column stays
when a session *is* named: it costs a value repeated down the page and buys a
row whose fields sit at the same position in both modes, so `cut -d'|' -f5` is
the file whichever way the script was called.

The session id prints in full rather than trimmed to a tail the way log_format
boxes an agent id. The whole id is what this script takes back as its argument,
so a column that could not be pasted into the next command would not be worth
its width.

The row id is not among the fields — it is this script's cursor, not a fact
about the read. It is still in the table for anyone querying it directly.

--main-only narrows the rows to the main thread's own reads, dropping every
subagent's. Those are the reads that land in the context a person is watching
grow, where a subagent's reads are spent and thrown away with it. It composes
with the session id or stands alone: with neither, it is every main thread the
table holds.

Both filters happen here rather than in the query, for the reason log_tail
filters its levels here: a skipped row is still a row this has seen, so the
cursor advances over it and a poll never re-reads what it already passed.

A database that does not exist yet is waited for rather than treated as an
error. This script is often started before the session that will write to it.
"""

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import file_read_store  # noqa: E402
from log_values import MAIN_AGENT_ID  # noqa: E402
from logs_config import LogsConfig  # noqa: E402

_DEFAULT_INTERVAL_SECONDS = 1.0
_DEFAULT_ENV = "dev"
_ENV_CHOICES = (_DEFAULT_ENV, "test")

# Where the unit test suites under logger/ point their own databases; --env
# test lets a person watch those same rows live instead of setting
# CLAUDE_HARNESS_LOGS_ROOT by hand.
_TEST_LOGS_ROOT = "./test_logs"

# What separates one value from the next, and what stands in for a value the
# table holds as NULL. The filler is the same word log_format prints for a
# missing model or parent, so a gap reads the same wherever it is met.
_FIELD_SEPARATOR = " | "
_MISSING_VALUE = "null"


def resolve_db_path(env):
    """The database --env selects, absent an explicit --db override."""
    if env == "test":
        return LogsConfig(root_path_override=_TEST_LOGS_ROOT).db_path
    return LogsConfig().db_path


def format_entry(entry):
    """One row as its values, separated by " | ".

    Every field goes through the same NULL filler, including the two token
    counts: a read that could not be measured prints `null` rather than a zero
    that would sum into a total as though it had cost nothing.
    """
    return _FIELD_SEPARATOR.join(_value(field) for field in (
        entry.read_at, entry.session_id, entry.agent_id, entry.tool_name,
        entry.file_path, entry.sonnet_tokens, entry.opus_tokens))


def _value(field):
    return _MISSING_VALUE if field is None else str(field)


def wanted(entry, session_id, main_only):
    """Whether this row is one the caller asked to see.

    A session_id of None is not a session that nothing matches — it is no
    session filter at all, which is what a caller who named none is asking for.
    """
    if session_id is not None and entry.session_id != session_id:
        return False
    return not main_only or entry.agent_id == MAIN_AGENT_ID


def print_new_entries(db_path, last_id, session_id, main_only=False,
                      out=None):
    """Print the wanted rows written after last_id. Returns the new last id.

    Split out from the loop so that it can be driven directly: one call is one
    poll, which is what the loop below does every second. A row that is not
    wanted is skipped but still counted as seen, so the id this returns is the
    last row read rather than the last row printed.
    """
    out = sys.stdout if out is None else out
    for entry in file_read_store.read_since(db_path, last_id):
        last_id = entry.id
        if wanted(entry, session_id, main_only):
            print(format_entry(entry), file=out)
    out.flush()
    return last_id


def follow(db_path, session_id, from_start=False, main_only=False,
           interval=_DEFAULT_INTERVAL_SECONDS, out=None):
    """Poll until interrupted, printing each wanted row once."""
    last_id = 0 if from_start else file_read_store.latest_id(db_path)
    while True:
        last_id = print_new_entries(db_path, last_id, session_id, main_only,
                                    out)
        time.sleep(interval)


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(
        description="Print file reads as they are recorded.")
    parser.add_argument(
        "session_id", nargs="?", default=None,
        help="the Claude Code session to show reads for; every other "
             "session's rows are skipped (default: show every session)")
    parser.add_argument(
        "--main-only", action="store_true",
        help="show only what the main agent read, dropping every subagent's "
             "reads")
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
        help="print the whole history first, not just what arrives from now "
             "on")
    parser.add_argument(
        "--interval", type=float, default=_DEFAULT_INTERVAL_SECONDS,
        help="seconds between polls (default: %(default)s)")
    return parser.parse_args(argv)


def main(argv=None):
    arguments = parse_arguments(argv)
    db_path = arguments.db or resolve_db_path(arguments.env)
    try:
        follow(db_path, arguments.session_id, arguments.from_start,
               arguments.main_only, arguments.interval)
    except KeyboardInterrupt:
        # Ctrl+C is how this script is meant to end, so it ends quietly.
        print()


if __name__ == "__main__":
    main()
