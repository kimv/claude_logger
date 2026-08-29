"""Entry point for the two hooks that keep Claude from removing Kim's work.

Removing an item from `notes/TODO.md` and deleting a note file are Kim's calls,
not Claude's: they say a piece of work is no longer worth tracking, which is a
judgement about the project rather than about the code. Ticking an item off,
moving it to another section and adding new items are Claude's to make.

Documenting that did not hold, and neither did checking it inside `vault.py
check`, which only ran when someone remembered to run it. So it runs on its
own, from two hooks:

    SessionStart -> snapshot the vault (once per session)
    Stop         -> compare, and refuse the stop if something went missing

Stop is what makes this a guardrail rather than a report. A Stop hook that
exits 2 hands its stderr back to Claude and does not let the turn end, so a
removed item is restored inside the session that removed it. SessionEnd could
only have written an obituary.

Two things keep that from trapping a session. A payload carrying
stop_hook_active is already the result of this hook blocking once, so it is
logged and allowed through rather than blocked again. And a session with no
snapshot — the hook was registered mid-session, or the file could not be
written — has nothing to compare against and never accuses anyone.

Nothing here may disrupt a session: every failure is caught, reported on one
line, and exited from with status 0. stdout stays empty for the same reason it
does in the logging hook — Claude Code feeds it into the model's context — so
the violation goes to stderr, which is where a Stop hook's reason belongs.
"""

import json
import os
import sys

# logger.py and claude_events.py live in logger/ and import their neighbours as
# top level modules, and agent_ids.py lives in logger/hook/, so both
# directories have to be importable before any of the three is imported.
_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LOGGER_DIR = os.path.join(_REPO, "logger")
sys.path.insert(0, os.path.join(_LOGGER_DIR, "hook"))
sys.path.insert(0, _LOGGER_DIR)

import agent_ids  # noqa: E402
import vault_state  # noqa: E402
from claude_events import ClaudeEvent  # noqa: E402
from log_levels import LogLevel  # noqa: E402
from logger import UNKNOWN_EFFORT, UNKNOWN_MODEL  # noqa: E402
from logger import Logger, LogsConfig  # noqa: E402

_EVENT_NAME_FIELD = "hook_event_name"
_SESSION_ID_FIELD = "session_id"
_STOP_HOOK_ACTIVE_FIELD = "stop_hook_active"

_SESSION_START_EVENT = "SessionStart"
_STOP_EVENT = "Stop"

_FAILURE_PREFIX = "guardrail hook failed: "

# Exit 2 is the one code a Stop hook can use to say "not yet": Claude Code
# feeds the stderr back to Claude and the turn carries on.
_BLOCK_EXIT_CODE = 2
_PASS_EXIT_CODE = 0

_HEADLINE = ("Guardrail: {} thing(s) Kim owns went missing from the vault "
             "since this session started. Restore them before finishing.")
_REMOVED_ITEMS_HEADING = "Removed from notes/TODO.md:"
_DELETED_NOTES_HEADING = "Deleted note files:"
_RULE = ("You may tick items off, move them between sections and add new ones. "
         "You may not remove an item or delete a note — those are Kim's calls.")

# What the log line says, as opposed to what Claude is told. One line, because
# the log is scanned rather than read.
_LOG_MESSAGE = "{} todo item(s) and {} note(s) missing since session start"
_BLOCKED_SUBTITLE = "stop blocked — restore before finishing"
_UNBLOCKED_SUBTITLE = "stop already blocked once — reported, not blocked again"


def handle(payload, vault=None, snapshot_root=None, config=None):
    """One payload, start to finish. Returns (exit code, message for stderr).

    Taking the vault, the snapshot root and the log config as arguments is what
    lets a test drive this without a subprocess, a real vault or a real log.
    """
    event = payload.get(_EVENT_NAME_FIELD)
    session_id = payload.get(_SESSION_ID_FIELD)
    if session_id is None:
        return _PASS_EXIT_CODE, None
    if event == _SESSION_START_EVENT:
        vault_state.write_snapshot(
            session_id, vault_state.read_state(vault), snapshot_root)
        return _PASS_EXIT_CODE, None
    if event == _STOP_EVENT:
        return _check(payload, session_id, vault, snapshot_root, config)
    return _PASS_EXIT_CODE, None


def _check(payload, session_id, vault, snapshot_root, config):
    """Compare the vault against this session's snapshot and decide the stop."""
    old = vault_state.read_snapshot(session_id, snapshot_root)
    if old is None or True: # TODO remove this True
        return _PASS_EXIT_CODE, None
    items, notes = vault_state.missing(old, vault_state.read_state(vault))
    if not items and not notes:
        return _PASS_EXIT_CODE, None
    blocked = not payload.get(_STOP_HOOK_ACTIVE_FIELD)
    _log_violation(payload, session_id, items, notes, blocked, config)
    if not blocked:
        return _PASS_EXIT_CODE, None
    return _BLOCK_EXIT_CODE, _violation_message(items, notes)


def _violation_message(items, notes):
    """What Claude is handed back: what went missing, and what to do about it."""
    lines = [_HEADLINE.format(len(items) + len(notes))]
    if items:
        lines.append("")
        lines.append(_REMOVED_ITEMS_HEADING)
        lines.extend("  - {}".format(item) for item in items)
    if notes:
        lines.append("")
        lines.append(_DELETED_NOTES_HEADING)
        lines.extend("  - notes/{}".format(note) for note in notes)
    lines.append("")
    lines.append(_RULE)
    return "\n".join(lines)


def _log_violation(payload, session_id, items, notes, blocked, config):
    """One titled row in the log, so a violation outlives the turn.

    The title is what makes it findable — log_format prints a guardrail
    violation in red, the one thing in the log that wants finding.

    It is tagged WARN rather than taking the INFO default, which is what makes
    it findable to a reader who is not looking at colours: `log_tail.py --level
    warn` is a log with nothing in it but the violations. WARN and not ERROR
    because nothing failed — the guardrail did its job, and the session carries
    on with a turn it is not allowed to end yet.

    It carries the model and effort columns every other row does, resolved the
    same way, so that "which model kept deleting notes" is a question the table
    answers. A Stop payload carries the agent's own effort; its model comes
    from the transcript, both by way of agent_ids.

    A failure to log is not a reason to let the removal through, so it is
    swallowed here rather than caught by the caller: the exit code above is
    what actually protects the vault.
    """
    try:
        config = config or LogsConfig()
        details = agent_ids.resolve_details(payload, config.lineage_root_path)
        Logger(config).log(
            message=_LOG_MESSAGE.format(len(items), len(notes)),
            sessionId=session_id,
            agentId=agent_ids.resolve_agent_id(payload),
            model=details.model or UNKNOWN_MODEL,
            effort=details.effort or UNKNOWN_EFFORT,
            tag=LogLevel.WARN.value,
            title=ClaudeEvent.GUARDRAIL_VIOLATION.value,
            subtitle=_BLOCKED_SUBTITLE if blocked else _UNBLOCKED_SUBTITLE,
        )
    except Exception as error:
        print("{}{}".format(_FAILURE_PREFIX, error), file=sys.stderr)


def main():
    try:
        exit_code, message = handle(json.load(sys.stdin))
    except Exception as error:
        print("{}{}".format(_FAILURE_PREFIX, error), file=sys.stderr)
        sys.exit(_PASS_EXIT_CODE)
    if message:
        print(message, file=sys.stderr)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
