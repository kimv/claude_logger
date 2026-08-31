"""A live panel of what a session has read, redrawn in place.

    python3 logger/session_panel.py                    # every recent session
    python3 logger/session_panel.py <session id>       # just that one
    python3 logger/session_panel.py --window 60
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
`logs` for the skills each reached for, what each ran as and is called, how
full its context was, and which agents exist at all. They are folded together
on agent_id in session_tree.py rather than joined in SQL — session_poll.py
asks both, and names the decision note behind it.

What is here is the driver: the pane, the redraw decision, the command line and
the frame. Asking the database is session_poll.py's job and the click-through
page is session_page.py's, so a caller wanting a tick's numbers without a
terminal loads neither the pane nor this.

The session id is optional, as it is in `file_read_tail.py`. Naming one draws
that session and nothing else, for as long as the panel runs, whether or not it
stays busy. Naming none draws every session that has logged anything in the
last minute — one tree each, stacked, under a single footer, rather than one
tree of all of them, which would not be a tree: they have no common root and
inventing one would claim a relationship that does not exist.

Any row counts as activity, so long as it names both a session and an agent.
Waiting for a file read or a skill meant a session that had started and was
working showed nothing at all, and the same widening one level down puts an
agent on the tree on its first log row rather than on its first read.

The window selects *sessions*, and each selected session is then drawn whole.
Drawing only the agents that were themselves busy in the window would cut
branches out of the middle of a tree — a quiet parent whose subagent is still
reading — and leave a shape that no longer says who spawned whom.

The window admits sessions and never removes them. It decides what is on the
frame when the panel starts, and it lets a session that starts later join —
but a session already drawn stays drawn until the panel stops, because a
session that blinks out while it is thinking is the one moment the reader most
wants it. The ones still active hold the top of the frame and the quiet ones
sit below them.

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

The panel is meant for a pane of its own next to `log_tail.py`. The Terminator
profile and saved layout that open the two together, the three profile keys
that earn their place in it, and the `remotinator hsplit` for a window that is
already open are in the vault:
notes/panelInTerminator.md.
"""

import argparse
import os
import shutil
import signal
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import db_option  # noqa: E402
import schema_age  # noqa: E402
import session_page  # noqa: E402
import session_panel_format  # noqa: E402
import session_poll  # noqa: E402
import session_tree  # noqa: E402

_DEFAULT_INTERVAL_SECONDS = 1.0

# How recently a session must have logged something to join the frame when no
# session is named. One minute because the panel answers "what is running now",
# and a tight window answers it more literally: a session that has said nothing
# for a minute was not started by whoever just opened this panel.
#
# It gates joining and never leaving — see ShownSessions. So this decides what
# the panel opens with, and after that it only ever lets more in. `--window`
# widens what a fresh panel starts with, which is the one thing a person still
# wants a knob for.
_DEFAULT_WINDOW_MINUTES = 1.0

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

# The columns come from the two schemas rather than being written out: this
# sentence named one of the eight and went stale the moment `logs` grew later
# columns of its own — notes/features/architecture/todos/readPathMigration.md.
_NOTHING_YET = (
    "No file reads or skills recorded for session {session}.\n"
    "Either no session by that id has read anything or reached for a skill "
    "yet, or this database predates a column the panel reads — {columns} — "
    "and no session has written to it since; one read from any live session "
    "migrates it.")

# What the no-session panel says instead of a frame, both while it is running
# and on the way out. It states the window because the window is the whole
# reason the frame is empty, and a panel that just showed nothing would read
# like one that had lost the database.
_NOTHING_ACTIVE = "No session has logged anything in the last {}."
_WATCHING = "Watching for one that does."


def render(polls, size, window_minutes=_DEFAULT_WINDOW_MINUTES, pages=None,
           unicode_safe=True, decorated=True):
    """One frame's lines, from one tick's polls.

    No sessions at all is only reachable with none named, and prints why the
    frame is empty rather than an empty frame. The window is named in that
    line, so `pages` and the tree building below are skipped entirely.
    """
    if not polls:
        return _idle_lines(window_minutes, size)
    trees = [(session_tree.build(session_id, poll), _url_of(pages, session_id))
             for session_id, poll in polls]
    return session_panel_format.frames(
        trees, size[0], size[1], unicode_safe=unicode_safe,
        decorated=decorated)


def _idle_lines(window_minutes, size):
    """The two lines a no-session panel shows while every session is quiet."""
    return [line[:size[0]] for line in
            (_NOTHING_ACTIVE.format(_minutes(window_minutes)), _WATCHING)]


def _minutes(window_minutes):
    """The window as it reads in a sentence: minute, 15 minutes, 2.5 minutes.

    The number prints as 15 rather than 15.0, and 2.5 is left alone. One is
    the default and so the common case, and "in the last 1 minutes" is not a
    sentence — it drops the digit rather than pluralising around it.
    """
    if window_minutes == 1:
        return "minute"
    return "{:g} minutes".format(window_minutes)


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


def follow(db_path, session_id, links,
           window_minutes=_DEFAULT_WINDOW_MINUTES,
           interval=_DEFAULT_INTERVAL_SECONDS, out=None, shown=None):
    """Poll until interrupted, repainting whenever anything changed.

    A frame is only written when the rows or the pane's size differ from the
    last tick. The rows are namedtuples in a list, so comparing them is exact
    and free, and the pages beside the database are rewritten on the same
    condition for the same reason: each is derived entirely from these rows, so
    equal rows mean identical pages.

    Which sessions to poll is asked again every tick, not once here, so a
    session that starts after the panel did is drawn on the frame after it
    starts. With a session named that call is a constant and costs nothing.

    `shown` carries what has already been drawn across those ticks, and is the
    caller's rather than this loop's because the frame printed after the loop
    ends has to hold the same sessions the last live one did.
    """
    out = sys.stdout if out is None else out
    pages = session_page.Pages(db_path) if links else None
    unicode_safe = _can_encode_box_drawing(out)
    last_polls = last_size = None
    while True:
        polls = session_poll.poll_all(
            db_path, session_poll.sessions_to_draw(db_path, session_id,
                                                  window_minutes,
                                                  shown=shown))
        size = _terminal_size()
        if (polls, size) != (last_polls, last_size):
            if pages is not None and polls != last_polls:
                pages.refresh(polls)
            lines = render(polls, size, window_minutes, pages, unicode_safe)
            out.write(paint_frame(lines))
            out.flush()
            last_polls, last_size = polls, size
        time.sleep(interval)


def follow_plainly(db_path, session_id,
                   window_minutes=_DEFAULT_WINDOW_MINUTES,
                   interval=_DEFAULT_INTERVAL_SECONDS, out=None, shown=None):
    """The same poll, printed as plain frames, for output that is not a screen.

    No escape sequences at all, a blank line between frames, and no page
    written — a run that was piped into `head` should leave nothing behind and
    should not have its numbers wrapped in anything that has to be stripped.
    """
    out = sys.stdout if out is None else out
    unicode_safe = _can_encode_box_drawing(out)
    last_polls = None
    while True:
        polls = session_poll.poll_all(
            db_path, session_poll.sessions_to_draw(db_path, session_id,
                                                  window_minutes,
                                                  shown=shown))
        if polls != last_polls:
            for line in render(polls, _terminal_size(), window_minutes,
                               unicode_safe=unicode_safe, decorated=False):
                print(line, file=out)
            print(file=out)
            out.flush()
            last_polls = polls
        time.sleep(interval)


def _url_of(pages, session_id):
    return None if pages is None else pages.url_for(session_id)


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


def run(db_path, session_id, links, window_minutes, interval, out=None):
    """Take the pane, poll until interrupted, and give the pane back.

    The teardown is in a finally rather than after the loop, because every way
    this ends — Ctrl+C, SIGTERM, an unexpected exception — has to leave the
    cursor visible and the pane restored. The last frame is printed again
    afterwards, on the normal screen: the alternate screen takes the panel with
    it when it goes, and the numbers it was showing are the reason anyone was
    watching.

    The run's ShownSessions is made here rather than inside the loop, because
    the frame printed on the way out has to hold what the last live frame held.
    Resolved from the window alone it would drop every session that had gone
    quiet, which is exactly the disappearance this is here to stop — and it
    would do it on the one frame that stays on the pane afterwards.
    """
    out = sys.stdout if out is None else out
    shown = session_poll.ShownSessions()
    out.write(_ENTER_ALT_SCREEN + _HIDE_CURSOR)
    out.flush()
    try:
        follow(db_path, session_id, links, window_minutes, interval, out,
               shown)
    except KeyboardInterrupt:
        pass
    finally:
        out.write(_SHOW_CURSOR + _LEAVE_ALT_SCREEN)
        out.flush()
        _print_last_frame(db_path, session_id, window_minutes, out, shown)


def _print_last_frame(db_path, session_id, window_minutes, out, shown=None):
    """One plain frame on the way out, so the pane keeps the final numbers."""
    try:
        polls = session_poll.poll_all(
            db_path, session_poll.sessions_to_draw(db_path, session_id,
                                                  window_minutes,
                                                  shown=shown))
        if not any(any(poll) for _, poll in polls):
            print(_nothing_drawn(session_id, window_minutes), file=out)
            return
        for line in render(polls, _terminal_size(), window_minutes,
                           unicode_safe=_can_encode_box_drawing(out),
                           decorated=out.isatty()):
            print(line, file=out)
    except Exception:
        return


def _nothing_drawn(session_id, window_minutes):
    """Why there is no frame: the named session is empty, or none was active.

    Two different facts and two different sentences. A session named on the
    command line that has no rows is very likely a mistyped id or a database
    from before the parent column, which is what the longer message explains;
    no session being active is just a quiet minute.
    """
    if session_id is None:
        return _NOTHING_ACTIVE.format(_minutes(window_minutes))
    return _NOTHING_YET.format(session=session_id,
                               columns=schema_age.later_columns_phrase())


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(
        description="Watch what a session has read, as a live panel. With no "
                    "session named, every one that has logged something in "
                    "the last --window minutes is drawn, a tree each, and "
                    "stays drawn until the panel stops.")
    parser.add_argument(
        "session_id", nargs="?", default=None,
        help="the Claude Code session to draw; with none named, every session "
             "that logged in the last --window minutes is drawn, one tree "
             "each, because a single tree of all of them would not be a tree")
    parser.add_argument(
        "--hyperlink", choices=_HYPERLINK_CHOICES, default=_DEFAULT_HYPERLINK,
        help="make each truncated id a clickable link to a page listing the "
             "full ids, written beside the database as session-<id>.html; "
             "auto means whenever stdout is a terminal (default: %(default)s)")
    db_option.add_arguments(parser)
    parser.add_argument(
        "--interval", type=float, default=_DEFAULT_INTERVAL_SECONDS,
        help="seconds between polls (default: %(default)s)")
    parser.add_argument(
        "--window", type=float, default=_DEFAULT_WINDOW_MINUTES,
        metavar="MINUTES",
        help="how recently a session must have logged something to join the "
             "frame when no session is named; one already drawn stays drawn "
             "until the panel stops, and this is ignored when a session is "
             "named (default: %(default)s)")
    arguments = parser.parse_args(argv)
    if arguments.window <= 0:
        parser.error("--window must be greater than zero; a window of nothing "
                     "would draw nothing, whatever is running")
    return arguments


def main(argv=None):
    arguments = parse_arguments(argv)
    db_path = arguments.db or db_option.resolve_db_path(
        arguments.env)
    signal.signal(signal.SIGTERM, _on_terminate)
    if not sys.stdout.isatty():
        _run_plainly(db_path, arguments)
        return
    run(db_path, arguments.session_id,
        _links_wanted(arguments.hyperlink, sys.stdout), arguments.window,
        arguments.interval)


def _run_plainly(db_path, arguments):
    """The not-a-terminal path: no pane to take, so nothing to give back."""
    try:
        follow_plainly(db_path, arguments.session_id, arguments.window,
                       arguments.interval, shown=session_poll.ShownSessions())
    except KeyboardInterrupt:
        pass
    except BrokenPipeError:
        # `| head` closes the pipe. Redirecting stdout at the fd level is what
        # stops the interpreter complaining about it again during shutdown.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


if __name__ == "__main__":
    main()
