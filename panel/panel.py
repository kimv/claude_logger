"""The live panel: take the pane, poll once a second, repaint one frame in
place, give the pane back.

The pane, the one-write frame and the plain mode follow
notes/features/telemetry/adrs/panelOwnsPane.md; which sessions are drawn
follows oneTreePerSession.md. Asking the database is panel/poll.py's job
and drawing a frame is panel/panel_format.py's.
"""

import argparse
import contextlib
import math
import os
import shutil
import signal
import sys
import time

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from panel import (config, hyperlink, keys, mouse, other_versions, page,
                   panel_format, poll, session_picker, top_agents, tree,
                   usage_row, version_notice, views)

_DEFAULT_INTERVAL_SECONDS = 1.0
_DEFAULT_WINDOW_MINUTES = 1.0

_ENTER_ALT_SCREEN = "\033[?1049h"
_LEAVE_ALT_SCREEN = "\033[?1049l"
_HIDE_CURSOR = "\033[?25l"
_SHOW_CURSOR = "\033[?25h"
_HOME = "\033[H"
_ERASE_LINE = "\033[K"
_ERASE_BELOW = "\033[J"
_BEGIN_SYNC = "\033[?2026h"
_END_SYNC = "\033[?2026l"

_FALLBACK_SIZE = (80, 24)
_BOX_DRAWING_PROBE = "├─└│…·↻×⌂"

_NOTHING_YET = "Nothing has been recorded for session {} yet."
_NOTHING_ACTIVE = "No session has logged anything in the last {}."
_WATCHING = "Watching for one that does."


def render(polls, size, window_minutes=_DEFAULT_WINDOW_MINUTES,
           unicode_safe=True, decorated=True, page_dir=None, usage=None,
           others=(), cap=top_agents.CAP):
    """One frame's lines from one tick's polls, under the usage row whenever
    the tick's `usage` readings are given and a line for each database in
    `others`, the rest fitted to what is left.

    `page_dir` set writes each session's click-through page from this same
    tick and links the frame's ids into it, so a count and the rows behind it
    can never disagree. `cap` is how many agents a tree draws, None for all.
    """
    return drawn(polls, size, window_minutes, unicode_safe, decorated,
                 page_dir, usage, others, cap).lines


def drawn(polls, size, window_minutes=_DEFAULT_WINDOW_MINUTES,
          unicode_safe=True, decorated=True, page_dir=None, usage=None,
          others=(), cap=top_agents.CAP):
    """The panel_format.Frame `render` draws: its lines, where on them each
    session's own `ctx` figure sits, counted from the frame's top, and the
    page each session's ids link into."""
    top = _top(usage, others, size[0], unicode_safe, decorated)
    body = _body(polls, (size[0], size[1] - len(top)), window_minutes,
                 unicode_safe, decorated, page_dir, cap)
    return panel_format.Frame(
        top + body.lines,
        [target._replace(line=target.line + len(top))
         for target in body.targets], body.pages)


def _top(usage, others, width, unicode_safe, decorated):
    """The lines over the trees: the usage row, then what to do about each
    database of another schema version that is being written."""
    row = [] if usage is None else [
        usage_row.line(usage, width, unicode_safe, decorated)]
    return row + version_notice.lines(others, width, unicode_safe, decorated)


def _body(polls, size, window_minutes, unicode_safe, decorated, page_dir,
          cap):
    """The frame under the usage row: every session's tree, or, with no
    sessions at all, reachable only with none named, why there are none."""
    if not polls:
        return panel_format.Frame(_idle_lines(window_minutes, size), [])
    trees = [tree.build(session_id, session_poll)
             for session_id, session_poll in polls]
    return panel_format.laid_out(trees, size[0], size[1],
                                 unicode_safe=unicode_safe,
                                 decorated=decorated,
                                 pages=write_pages(page_dir, polls, trees),
                                 cap=cap)


def write_pages(page_dir, polls, trees):
    """{session id: its page} once each page is written, or None for a run
    with no pages; a session whose page cannot be written is left unlinked."""
    if page_dir is None:
        return None
    written = {}
    for (session_id, session_poll), built in zip(polls, trees):
        try:
            path = page.path_for(page_dir, session_id)
            page.write(path, built, session_poll.reads,
                       session_poll.kept_from,
                       session_poll.compaction_contexts)
            written[session_id] = path
        except (OSError, ValueError):
            continue
    return written


def _idle_lines(window_minutes, size):
    """The two lines a no-session panel shows while every session is quiet."""
    return [line[:size[0]] for line in
            (_NOTHING_ACTIVE.format(_minutes(window_minutes)), _WATCHING)]


def _minutes(window_minutes):
    """The window as a sentence reads it: minute, 15 minutes, 2.5 minutes."""
    if window_minutes == 1:
        return "minute"
    return "{:g} minutes".format(window_minutes)


def paint_frame(lines):
    """One frame's bytes: home, each line drawn over what was there and its
    tail erased, then everything below erased, all inside one write."""
    body = "".join(line + _ERASE_LINE + "\r\n" for line in lines[:-1])
    last = lines[-1] + _ERASE_LINE if lines else ""
    return _BEGIN_SYNC + _HOME + body + last + _ERASE_BELOW + _END_SYNC


def follow(db_path, session_id, window_minutes=_DEFAULT_WINDOW_MINUTES,
           interval=_DEFAULT_INTERVAL_SECONDS, out=None, shown=None,
           decorated=True, page_dir=None, cap=top_agents.CAP, keyboard=None):
    """Poll until interrupted, writing a frame only when the polls, the usage
    readings, the pane's size or the other versions' databases being written
    differ from the last tick's: painted in place on a screen, or plain with a
    blank line between frames for output that is not one.

    The pages are rewritten on that same condition: they are derived entirely
    from the rows, so "the rows are equal" and "the pages are identical" are
    one statement. A usage window whose reset passes drops out of the
    readings, so that repaints too.

    With a `keyboard`, the file descriptor of the terminal keys and clicks
    are read from, a frame with every agent is drawn whole and scrolled in
    the pane rather than cut to it, and a click on a session's `ctx` swaps
    the frame for that session's subagent stats;
    notes/features/telemetry/adrs/searchPicksSession.md and
    contextClickOpensStats.md.
    """
    out = sys.stdout if out is None else out
    unicode_safe = _can_encode_box_drawing(out)
    view = None if keyboard is None else views.Views(unicode_safe, decorated)
    last = None
    while True:
        tick = _tick(db_path, session_id, window_minutes, shown)
        if tick != last:
            polls, usage, size, others = tick
            frame = drawn(polls, _room(size, cap, decorated and view is None),
                          window_minutes, unicode_safe, decorated, page_dir,
                          usage, others, cap)
            _write(out, frame.lines if view is None
                   else view.show(frame, polls, size), decorated)
            last = tick
        _wait(out, interval, keyboard, view)


def _write(out, lines, decorated):
    """One frame out: painted in place on a screen, or plain with a blank line
    after it for output that is not one."""
    out.write(paint_frame(lines) if decorated else plain_frame(lines))
    out.flush()


def _wait(out, interval, keyboard, view):
    """The interval slept out, or with a keyboard to read, spent repainting
    the view each time a key or a click changes it until the interval is
    up."""
    if view is None:
        time.sleep(interval)
        return
    deadline = time.monotonic() + interval
    left = interval
    while left > 0:
        if view.press(keys.typed(keyboard, left)):
            _write(out, view.lines(), True)
        left = deadline - time.monotonic()


def _tick(db_path, session_id, window_minutes, shown):
    """Everything one frame is drawn from, comparable with the tick before:
    the polls, the usage readings, the pane's size, and the databases of
    other schema versions being written."""
    return (poll.poll_all(db_path, session_id, window_minutes, shown),
            poll.usage_readings(db_path), _terminal_size(),
            other_versions.being_written(db_path, window_minutes))


def plain_frame(lines):
    """One frame for a pipe: the lines, then a blank one, no escapes."""
    return "".join(line + "\n" for line in lines) + "\n"


def _terminal_size():
    """The pane's size now, asked each tick; a zero answer, which a fresh
    pseudo-terminal gives, falls back the same as a failed ioctl."""
    size = shutil.get_terminal_size(fallback=_FALLBACK_SIZE)
    columns = size.columns if size.columns > 0 else _FALLBACK_SIZE[0]
    lines = size.lines if size.lines > 0 else _FALLBACK_SIZE[1]
    return (columns, lines)


def _room(size, cap, cut_to_the_pane):
    """The size a frame is fitted to: the pane's, or its width alone when
    every agent is asked for and nothing cuts the frame to the pane, since
    no pane holds it or it scrolls in one;
    notes/features/telemetry/adrs/searchPicksSession.md."""
    return size if cut_to_the_pane or cap is not None else (size[0], math.inf)


def _can_encode_box_drawing(out):
    """Whether this stream can write the tree connectors, asked once."""
    try:
        _BOX_DRAWING_PROBE.encode(out.encoding or "utf-8")
        return True
    except Exception:
        return False


def _on_terminate(signum, frame):
    """SIGTERM as an exception, so the teardown in `run` still happens."""
    raise SystemExit(0)


def run(db_path, session_id, window_minutes, interval, out=None,
        page_dir=None, cap=top_agents.CAP, keyboard=None):
    """Take the pane, poll until interrupted, give the pane back, then print
    the last frame plainly on the normal screen; a `keyboard` to scroll and
    click with stops echoing and has clicks reported for as long as the pane
    is taken."""
    out = sys.stdout if out is None else out
    shown = poll.ShownSessions()
    out.write(_ENTER_ALT_SCREEN + _HIDE_CURSOR)
    out.flush()
    try:
        with keys.unechoed(keyboard), _clicks_reported(out, keyboard):
            follow(db_path, session_id, window_minutes, interval, out, shown,
                   page_dir=page_dir, cap=cap, keyboard=keyboard)
    except KeyboardInterrupt:
        pass
    finally:
        out.write(_SHOW_CURSOR + _LEAVE_ALT_SCREEN)
        out.flush()
        _print_last_frame(db_path, session_id, window_minutes, out, shown,
                          page_dir, cap)


@contextlib.contextmanager
def _clicks_reported(out, keyboard):
    """The terminal reporting clicks for as long as the block runs, turned
    off again however it ends, and before the keyboard's mode is put back;
    nothing is asked of a run with no `keyboard` to read them off."""
    if keyboard is None:
        yield
        return
    out.write(mouse.ON)
    out.flush()
    try:
        yield
    finally:
        out.write(mouse.OFF)
        out.flush()


def _print_last_frame(db_path, session_id, window_minutes, out, shown=None,
                      page_dir=None, cap=top_agents.CAP):
    """One frame on the way out, so the pane keeps the final numbers, its ids
    still linked into the pages that outlive the panel."""
    try:
        for line in _last_lines(db_path, session_id, window_minutes, out,
                                shown, page_dir, cap):
            print(line, file=out)
    except Exception:
        return


def _last_lines(db_path, session_id, window_minutes, out, shown, page_dir,
                cap):
    """The last frame's lines, or with nothing to draw why there is nothing,
    under what to do about the other versions' databases being written."""
    polls, usage, size, others = _tick(db_path, session_id, window_minutes,
                                       shown)
    drawn_as = (_can_encode_box_drawing(out), out.isatty())
    if any(any(session_poll) for _, session_poll in polls):
        return render(polls, _room(size, cap, False), window_minutes,
                      *drawn_as, page_dir=page_dir, usage=usage,
                      others=others, cap=cap)
    return version_notice.lines(others, size[0], *drawn_as) + [
        _nothing_drawn(session_id, window_minutes)]


def _nothing_drawn(session_id, window_minutes):
    """Why there is no frame: the named session is empty, or none was active."""
    if session_id is None:
        return _NOTHING_ACTIVE.format(_minutes(window_minutes))
    return _NOTHING_YET.format(session_id)


def parse_arguments(argv=None):
    parser = _parser()
    return _checked(parser, parser.parse_args(argv))


def _parser():
    """Past the body cap because it is one add_argument per flag: the help
    text is the panel's documentation and belongs beside the flag it explains.
    """
    parser = argparse.ArgumentParser(
        description="Watch what each session's agents have read, as a live "
                    "panel. With no session named, every one that logged "
                    "something in the last --window minutes is drawn, a "
                    "tree each, and stays drawn until the panel stops.")
    parser.add_argument(
        "session_id", nargs="?", default=None,
        help="the Claude Code session to draw; with none named, every session "
             "that logged in the last --window minutes is drawn, one tree "
             "each, because a single tree of all of them would not be a tree")
    parser.add_argument(
        "--db", default=config.db_path(), metavar="PATH",
        help="the panel database to watch (default: %(default)s)")
    parser.add_argument(
        "--interval", type=float, default=_DEFAULT_INTERVAL_SECONDS,
        help="seconds between polls (default: %(default)s)")
    parser.add_argument(
        "--hyperlink", choices=hyperlink.CHOICES, default=hyperlink.AUTO,
        help="whether each id is a clickable link to the page listing what "
             "that agent read, written beside the database as "
             "session-<id>.html; no terminal can be asked whether it "
             "understands the escape, so `auto` links whenever the output is "
             "a terminal and `never` turns off the links and the page alike "
             "(default: %(default)s)")
    parser.add_argument(
        "--window", type=float, default=_DEFAULT_WINDOW_MINUTES,
        metavar="MINUTES",
        help="how recently a session must have logged something to join the "
             "frame when no session is named; one already drawn stays drawn "
             "until the panel stops, and this is ignored when a session is "
             "named (default: %(default)s)")
    parser.add_argument(
        "--search", action="store_true",
        help="list the sessions that logged last, {} at a time and whatever "
             "--window says, ask which one to draw, then draw it alone with "
             "every agent it holds rather than its dearest {}, scrolled with "
             "the arrow keys, PgUp, PgDn, Home and End when it is taller than "
             "the pane; takes no session id and needs a terminal to ask "
             "on".format(
                 session_picker.PAGE, top_agents.CAP))
    return parser


def _checked(parser, arguments):
    """The parsed arguments, or the parser's own exit for a window of nothing,
    which would draw nothing whatever is running, for an interval of nothing,
    which would poll without ever sleeping, and for a session named beside
    the flag that asks for one."""
    if arguments.window <= 0:
        parser.error("--window must be greater than zero")
    if arguments.interval <= 0:
        parser.error("--interval must be greater than zero")
    if arguments.search and arguments.session_id is not None:
        parser.error("--search asks which session to draw: name none with it")
    return arguments


def main(argv=None):
    arguments = parse_arguments(argv)
    signal.signal(signal.SIGTERM, _on_terminate)
    if arguments.search:
        arguments.session_id = _picked(arguments.db)
        if arguments.session_id is None:
            return
    if not sys.stdout.isatty():
        _run_plainly(arguments)
        return
    run(arguments.db, arguments.session_id, arguments.window,
        arguments.interval, page_dir=_page_dir(arguments, True),
        cap=_cap(arguments), keyboard=_keyboard(arguments))


def _picked(db_path):
    """The session `--search` was answered with, asked on stderr so a run
    whose frames are piped still asks on the screen; None for no answer."""
    return session_picker.pick(db_path, sys.stdin, sys.stderr,
                               _terminal_size()[0],
                               _can_encode_box_drawing(sys.stderr))


def _cap(arguments):
    """How many agents a tree draws: every one of a session searched for."""
    return None if arguments.search else top_agents.CAP


def _keyboard(arguments):
    """Where keys and clicks are read: stdin for a search, which has already
    found it a terminal, and for any other run only when it is the terminal
    the frames are painted on, with this process in its foreground; None
    otherwise, since taking it would stop a background job or leave another
    terminal reporting clicks nobody reads."""
    if arguments.search or _painted_on(sys.stdin, sys.stdout):
        return sys.stdin.fileno()
    return None


def _painted_on(stdin, stdout):
    """Whether `stdin` is the terminal `stdout` writes to and this process
    holds its foreground; False for a closed stdin, a pipe or a file."""
    try:
        keyboard = stdin.fileno()
        return (os.ttyname(keyboard) == os.ttyname(stdout.fileno())
                and os.tcgetpgrp(keyboard) == os.getpgrp())
    except (AttributeError, OSError, ValueError):
        return False


def _page_dir(arguments, is_a_terminal):
    """Where the click-through pages go — beside the database — or None when
    `--hyperlink` says this run writes neither the links nor the pages."""
    if not hyperlink.wanted(arguments.hyperlink, is_a_terminal):
        return None
    return os.path.dirname(os.path.abspath(arguments.db))


def _run_plainly(arguments):
    """The not-a-terminal path: no pane to take, so nothing to give back;
    a closed pipe is swallowed at the fd level so shutdown stays quiet."""
    try:
        follow(arguments.db, arguments.session_id, arguments.window,
               arguments.interval, shown=poll.ShownSessions(), decorated=False,
               page_dir=_page_dir(arguments, False), cap=_cap(arguments))
    except KeyboardInterrupt:
        pass
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


if __name__ == "__main__":
    main()
