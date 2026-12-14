"""The keys typed and the clicks made in the pane while the panel waits
between polls, read as they arrive and never echoed, a wheel notch read as the
arrow it scrolls by; notes/features/telemetry/adrs/searchPicksSession.md.
"""

import contextlib
import os
import select
import termios
import time
import tty

from panel import mouse

UP = "up"
DOWN = "down"
PAGE_UP = "page up"
PAGE_DOWN = "page down"
HOME = "home"
END = "end"

_SEQUENCES = {
    b"\033[A": UP, b"\033OA": UP, b"k": UP,
    b"\033[B": DOWN, b"\033OB": DOWN, b"j": DOWN,
    b"\033[5~": PAGE_UP, b"\033[6~": PAGE_DOWN,
    b"\033[H": HOME, b"\033OH": HOME, b"\033[1~": HOME, b"\033[7~": HOME,
    b"\033[F": END, b"\033OF": END, b"\033[4~": END, b"\033[8~": END,
}
_LONGEST = max(len(sequence) for sequence in _SEQUENCES)
_WHEEL = {mouse.WHEEL_UP: UP, mouse.WHEEL_DOWN: DOWN}
_READ_SIZE = 1024


@contextlib.contextmanager
def unechoed(fd):
    """The terminal on `fd` handing over each key as it is pressed and echoing
    none, put back as it was found however the block ends, with whatever is
    still unread thrown away so no key or mouse report reaches the shell;
    nothing is touched for a `fd` of None."""
    if fd is None:
        yield
        return
    saved = termios.tcgetattr(fd)
    tty.setcbreak(fd)
    try:
        yield
    finally:
        termios.tcsetattr(fd, termios.TCSAFLUSH, saved)


def typed(fd, timeout):
    """The keys pressed and the clicks made on `fd` within `timeout` seconds,
    returned as soon as any are; an empty list once the time is up, and for a
    terminal that has gone, after the time it would have waited."""
    readable, _, _ = select.select([fd], [], [], timeout)
    if not readable:
        return []
    data = os.read(fd, _READ_SIZE)
    if not data:
        time.sleep(timeout)
    return parse(data)


def parse(data):
    """The keys and the mouse.Click values in `data`, read left to right, the
    longest sequence first; a byte that starts no known sequence is skipped,
    and a mouse report that is not a click or a wheel notch is skipped whole."""
    events, at = [], 0
    while at < len(data):
        size, event = _next(data, at)
        if event is not None:
            events.append(event)
        at += size or 1
    return events


def _next(data, at):
    """(how many bytes the sequence starting at `at` takes, the key or click it
    is, None for neither), a mouse report looked for before any key."""
    size, meaning = mouse.report(data, at)
    if size:
        return size, _WHEEL.get(meaning, meaning)
    size = _matched(data, at)
    return size, _SEQUENCES.get(data[at:at + size])


def _matched(data, at):
    """How long the known sequence starting at `at` is, 0 for none."""
    for size in range(_LONGEST, 0, -1):
        if data[at:at + size] in _SEQUENCES:
            return size
    return 0
