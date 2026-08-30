"""A live panel of what one session has read, redrawn in place.

    python3 logger/session_panel.py <session id>
    python3 logger/session_panel.py <session id> --hyperlink never
    python3 logger/session_panel.py <session id> --env test

`file_read_tail.py` prints one line per read, as it lands. That is the right
shape for `cut` and for a spreadsheet, and the wrong shape for the question
asked while a session is still running: how much has it spent so far, which
agent spent it, and what each of them loaded. A running total belongs on a line
that gets rewritten, not on one that scrolls away — so this is the other reader
over the same table. It polls once a second, folds the session's reads into the
tree of agents that made them, and repaints one frame. Nothing scrolls, and
nothing accumulates.

Each poll reads two tables, not one: `file_reads` for what each agent read, and
`logs` for the `Skill Triggered` rows that say which skills it reached for.
They are folded together on agent_id in session_tree.py rather than joined in
SQL — see poll below, and the decision note it names.

The session id is required, unlike in `file_read_tail.py` where it is optional.
A tail with no session named interleaves every session in the table, which
reads fine; a tree of every session at once would not be a tree.

The old tailer is untouched and still works exactly as it did.

## The pane

The panel takes the alternate screen — the same screen `less` and `vim` use —
and gives it back on exit. That is what makes a resize correct: there is no
scrollback to reflow, so a new size is just a repaint, where a panel that
repainted by walking the cursor up N lines would smear the moment N stopped
matching the reflowed frame above it. It also means an hour of redraws leaves
nothing behind in the pane's own history. The one thing the alternate screen
costs is that the panel vanishes when it ends, so the last frame is printed
once more on the way out, plainly, on the normal screen.

Each frame is one string and one write. The order inside it matters: draw over
what is there, then erase whatever the new frame did not cover. Erasing first
and drawing after is what produces the flicker people blame on the redraw — the
pane is genuinely empty for the moment between the two.

## Clicking an id

Every id on the frame is boxed to four characters, so the columns line up. Four
characters cannot be pasted into anything, so each one is an OSC 8 hyperlink to
a page this writes beside the database, listing every agent's full id — see
session_page.py.

In Terminator a link needs **Ctrl+left-click** unless *Preferences → Global →
"Open links with a single click"* is on; there is no right-click "Open link"
for these, because Terminator's popup menu only consults its regex matcher.
There is no way to ask a terminal whether it supports OSC 8 at all, so
`--hyperlink` follows what `ls --hyperlink` does: `auto` (the default) means
whenever stdout is a terminal, and `never` turns both the escapes and the page
off. The page path is printed by `--help`, so it can always be opened by hand.

## Watching it beside the log

The panel is meant for a pane of its own next to `log_tail.py`. In Terminator,
Split Horizontally builds a `VPaned`, so a saved layout for the two is:

    [profiles]
      [[monitor]]
        scrollback_lines = 200
        disable_mousewheel_zoom = True
        exit_action = hold
        use_custom_command = False
    [layouts]
      [[agents]]
        [[[window0]]]
          type = Window
          parent = ""
        [[[child1]]]
          type = VPaned
          parent = window0
          order = 0
          ratio = 0.5
        [[[terminal1]]]
          type = Terminal
          parent = child1
          order = 0
          profile = monitor
          command = python3 logger/session_panel.py <session id>
        [[[terminal2]]]
          type = Terminal
          parent = child1
          order = 1
          profile = monitor

launched with `terminator -l agents`. Three of those profile keys earn their
place: `exit_action = hold` keeps the pane open when the command dies, since a
layout command replaces the shell and would otherwise take the traceback with
it; `scrollback_lines` is small because a redrawing panel has no history worth
keeping; and `disable_mousewheel_zoom` stops a stray Ctrl+wheel changing the
cell grid mid-redraw. Never set `use_custom_command = True` in a profile a
layout uses — the profile's command wins over the layout's, and both panes
silently run the same thing. Ctrl+Shift+X zooms a pane; Ctrl+Shift+Z scales the
font instead, which reflows the frame.

To split a window that is already open, `remotinator hsplit -x python3
logger/session_panel.py <session id>` runs it in the new pane — though not in a
window launched from a saved layout, which is not on the DBus session.
"""

import argparse
import os
import shutil
import signal
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import file_read_store  # noqa: E402
import log_store  # noqa: E402
import session_page  # noqa: E402
import session_panel_format  # noqa: E402
import session_tree  # noqa: E402
from claude_events import ClaudeEvent  # noqa: E402
from logger import LogsConfig  # noqa: E402

# The title the skill rows carry in the `logs` table. Named here rather than in
# log_store, which owns that table and deliberately knows nothing about what
# any one title means.
_SKILL_TITLE = ClaudeEvent.SKILL_TRIGGERED.value

_DEFAULT_INTERVAL_SECONDS = 1.0
_DEFAULT_ENV = "dev"
_ENV_CHOICES = (_DEFAULT_ENV, "test")

# Where the unit test suites under logger/ point their own databases; --env
# test lets a person watch those same rows live instead of setting
# CLAUDE_HARNESS_LOGS_ROOT by hand. The same option file_read_tail.py carries.
_TEST_LOGS_ROOT = "./test_logs"

_HYPERLINK_CHOICES = ("auto", "always", "never")
_DEFAULT_HYPERLINK = "auto"

# Entering the alternate screen clears it, so nothing sends an erase-display
# after it — and nothing ever sends CSI 3J, which erases the scrollback that
# belongs to whoever was using the pane first.
_ENTER_ALT_SCREEN = "\033[?1049h"
_LEAVE_ALT_SCREEN = "\033[?1049l"
_HIDE_CURSOR = "\033[?25l"
_SHOW_CURSOR = "\033[?25h"
_HOME = "\033[H"
_ERASE_LINE = "\033[K"
_ERASE_BELOW = "\033[J"

# Synchronized output: hold the frame until it is complete, then show it all at
# once. VTE knows this mode and keeps it permanently reset, so under Terminator
# it costs sixteen bytes a frame and does nothing — the single write and the
# draw-then-erase order are what actually keep the panel from tearing there.
# It is sent anyway because it works the moment the same script is run under a
# terminal that implements it, and because a terminal that has never heard of
# it ignores an unknown private mode.
_BEGIN_SYNC = "\033[?2026h"
_END_SYNC = "\033[?2026l"

_FALLBACK_SIZE = (80, 24)

_NOTHING_YET = (
    "No file reads or skills recorded for session {}.\n"
    "Either no session by that id has read anything or reached for a skill "
    "yet, or the database predates the parent agent id column and no session "
    "has written to it since — one read from any live session migrates it.")


def resolve_db_path(env):
    """The database --env selects, absent an explicit --db override."""
    if env == "test":
        return LogsConfig(root_path_override=_TEST_LOGS_ROOT).db_path
    return LogsConfig().db_path


def poll(db_path, session_id):
    """This session's reads and skills, folded per agent. One tick's data.

    Two queries against the same database rather than one join. The two tables
    answer different questions and an agent can be in either without being in
    the other, so a join would have to be an outer one in both directions —
    which SQLite cannot write directly — and would multiply a five-read agent's
    rows by its three skills before anything was summed. Folding them together
    is session_tree.build's job, on agent_id. See the decision note
    notes/features/telemetry/adrs/Two tables, folded in Python rather than
    joined in SQL.md.

    Returned as one tuple so the caller has one value to compare against the
    last tick: a frame is redrawn when either table moved, and a poll that
    returned two values separately would have made that two comparisons that
    could get out of step.
    """
    return (file_read_store.totals_by_agent(db_path, session_id),
            log_store.messages_by_agent(db_path, session_id, _SKILL_TITLE))


def render(rows, session_id, size, url_for=None, unicode_safe=True,
           decorated=True):
    """One frame's lines, from one poll's rows."""
    tree = _tree(rows, session_id)
    return session_panel_format.frame(
        tree, size[0], size[1], url_for=url_for, unicode_safe=unicode_safe,
        decorated=decorated)


def _tree(rows, session_id):
    """One poll's two lists, as the tree everything downstream draws from."""
    reads, skills = rows
    return session_tree.build(session_id, reads, skills)


def paint_frame(lines):
    """The bytes of one frame: home, draw each line over what was there, erase.

    Every line ends with an erase-to-end-of-line rather than being padded out
    with spaces, so a line that shortened does not leave the tail of the last
    one behind it, and a single erase-below at the end clears whatever rows the
    frame no longer reaches. Assembled into one string because a frame written
    in pieces can be repainted by the terminal halfway through.
    """
    body = "".join(line + _ERASE_LINE + "\r\n" for line in lines[:-1])
    last = lines[-1] + _ERASE_LINE if lines else ""
    return (_BEGIN_SYNC + _HOME + body + last + _ERASE_BELOW + _END_SYNC)


def follow(db_path, session_id, links, interval=_DEFAULT_INTERVAL_SECONDS,
           out=None):
    """Poll until interrupted, repainting whenever anything changed.

    A frame is only written when the rows or the pane's size differ from the
    last tick. The rows are namedtuples in a list, so comparing them is exact
    and free, and the page beside the database is rewritten on the same
    condition for the same reason: it is derived entirely from these rows, so
    equal rows mean an identical page.
    """
    out = sys.stdout if out is None else out
    url_for = _page_writer(db_path, session_id) if links else None
    unicode_safe = _can_encode_box_drawing(out)
    last_rows = last_size = None
    lines = []
    while True:
        rows, size = poll(db_path, session_id), _terminal_size()
        if (rows, size) != (last_rows, last_size):
            if url_for is not None and rows != last_rows:
                url_for.refresh(rows, session_id)
            lines = render(rows, session_id, size, _url_of(url_for),
                           unicode_safe)
            out.write(paint_frame(lines))
            out.flush()
            last_rows, last_size = rows, size
        time.sleep(interval)


def follow_plainly(db_path, session_id, interval=_DEFAULT_INTERVAL_SECONDS,
                   out=None):
    """The same poll, printed as plain frames, for output that is not a screen.

    No escape sequences at all, a blank line between frames, and no page
    written — a run that was piped into `head` should leave nothing behind and
    should not have its numbers wrapped in anything that has to be stripped.
    """
    out = sys.stdout if out is None else out
    unicode_safe = _can_encode_box_drawing(out)
    last_rows = None
    while True:
        rows = poll(db_path, session_id)
        if rows != last_rows:
            for line in render(rows, session_id, _terminal_size(),
                               unicode_safe=unicode_safe, decorated=False):
                print(line, file=out)
            print(file=out)
            out.flush()
            last_rows = rows
        time.sleep(interval)


class _PageWriter:
    """The click-through page, and the URLs into it.

    Held as an object rather than a closure because the panel has to be able to
    say two things to it — here are new rows, and what is the URL for this
    agent — and because the path it writes to is worth being able to print.
    """

    def __init__(self, path):
        self.path = path

    def refresh(self, rows, session_id):
        session_page.write(self.path, _tree(rows, session_id))

    def url(self, agent_id):
        return session_page.url(self.path, agent_id)


def _page_writer(db_path, session_id):
    return _PageWriter(session_page.page_path(db_path, session_id))


def _url_of(writer):
    return None if writer is None else writer.url


def _terminal_size():
    """The pane's size now, asked once a tick rather than watched for.

    No SIGWINCH handler: a handler can fire in the middle of the one write a
    frame is made of, and a size that is a second stale is inside what a person
    resizing a window notices — the same argument the poll interval already
    makes about new rows.

    The fallback is applied here as well as passed in, because
    shutil.get_terminal_size only uses its own for an ioctl that *failed*
    before Python 3.11 — one that succeeds and answers zero is passed straight
    through, and a terminal answering zero is not hypothetical: it is what a
    pseudo-terminal reports until something sets its size. A zero height makes
    every line fall outside the frame, so the panel would draw nothing at all
    and give no reason for it.
    """
    size = shutil.get_terminal_size(fallback=_FALLBACK_SIZE)
    columns = size.columns if size.columns > 0 else _FALLBACK_SIZE[0]
    lines = size.lines if size.lines > 0 else _FALLBACK_SIZE[1]
    return (columns, lines)


def _can_encode_box_drawing(out):
    """Whether this stream can write the tree connectors.

    Asked once, at the start. A UnicodeEncodeError raised inside the write
    would end the loop from the alternate screen — recoverable, since the
    teardown runs, but a panel that dies on a locale is worse than one drawn
    out of dashes.
    """
    try:
        "├─└│…·".encode(out.encoding or "utf-8")
        return True
    except Exception:
        return False


def _links_wanted(choice, out):
    """Whether to emit hyperlinks, and so whether to write the page at all.

    `auto` is a terminal, the same rule `ls --hyperlink=auto` uses. There is no
    way to ask a terminal whether it understands OSC 8 — the specification says
    so outright — so `always` exists for the cases the guess gets wrong.
    """
    if choice == "never":
        return False
    if choice == "always":
        return True
    return out.isatty()


def _on_terminate(signum, frame):
    """Turn SIGTERM into an exception, so the teardown below still runs.

    Without this the process dies where it stands, leaving the pane on the
    alternate screen with an invisible cursor. SIGKILL cannot be helped;
    `reset` is the answer to that one.
    """
    raise SystemExit(0)


def run(db_path, session_id, links, interval, out=None):
    """Take the pane, poll until interrupted, and give the pane back.

    The teardown is in a finally rather than after the loop, because every way
    this ends — Ctrl+C, SIGTERM, an unexpected exception — has to leave the
    cursor visible and the pane restored. The last frame is printed again
    afterwards, on the normal screen: the alternate screen takes the panel with
    it when it goes, and the numbers it was showing are the reason anyone was
    watching.
    """
    out = sys.stdout if out is None else out
    out.write(_ENTER_ALT_SCREEN + _HIDE_CURSOR)
    out.flush()
    try:
        follow(db_path, session_id, links, interval, out)
    except KeyboardInterrupt:
        pass
    finally:
        out.write(_SHOW_CURSOR + _LEAVE_ALT_SCREEN)
        out.flush()
        _print_last_frame(db_path, session_id, out)


def _print_last_frame(db_path, session_id, out):
    """One plain frame on the way out, so the pane keeps the final numbers."""
    try:
        rows = poll(db_path, session_id)
        if not any(rows):
            print(_NOTHING_YET.format(session_id), file=out)
            return
        for line in render(rows, session_id, _terminal_size(),
                           unicode_safe=_can_encode_box_drawing(out),
                           decorated=out.isatty()):
            print(line, file=out)
    except Exception:
        return


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(
        description="Watch what one session has read, as a live panel.")
    parser.add_argument(
        "session_id",
        help="the Claude Code session to draw; required, because a tree of "
             "every session at once would not be a tree")
    parser.add_argument(
        "--hyperlink", choices=_HYPERLINK_CHOICES, default=_DEFAULT_HYPERLINK,
        help="make each truncated id a clickable link to a page listing the "
             "full ids, written beside the database as session-<id>.html; "
             "auto means whenever stdout is a terminal (default: %(default)s)")
    parser.add_argument(
        "--db", default=None,
        help="database to watch (default: resolved from --env)")
    parser.add_argument(
        "--env", choices=_ENV_CHOICES, default=_DEFAULT_ENV,
        help="which database --db defaults to: dev is the one in "
             "logs.config, test is the one the unit tests under logger/ "
             "write to (default: %(default)s)")
    parser.add_argument(
        "--interval", type=float, default=_DEFAULT_INTERVAL_SECONDS,
        help="seconds between polls (default: %(default)s)")
    return parser.parse_args(argv)


def main(argv=None):
    arguments = parse_arguments(argv)
    db_path = arguments.db or resolve_db_path(arguments.env)
    signal.signal(signal.SIGTERM, _on_terminate)
    if not sys.stdout.isatty():
        _run_plainly(db_path, arguments)
        return
    run(db_path, arguments.session_id,
        _links_wanted(arguments.hyperlink, sys.stdout), arguments.interval)


def _run_plainly(db_path, arguments):
    """The not-a-terminal path: no pane to take, so nothing to give back."""
    try:
        follow_plainly(db_path, arguments.session_id, arguments.interval)
    except KeyboardInterrupt:
        pass
    except BrokenPipeError:
        # `| head` closes the pipe. Redirecting stdout at the fd level is what
        # stops the interpreter complaining about it again during shutdown.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


if __name__ == "__main__":
    main()
