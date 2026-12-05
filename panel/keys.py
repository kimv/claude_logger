"""The keys typed into the pane while the panel waits between polls, read as
they are pressed and never echoed;
notes/features/telemetry/adrs/searchPicksSession.md.
"""

import contextlib
import os
import select
import termios
import time
import tty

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
_READ_SIZE = 1024


@contextlib.contextmanager
def unechoed(fd):
    """The terminal on `fd` handing over each key as it is pressed and echoing
    none, put back as it was found however the block ends; nothing is touched
    for a `fd` of None."""
    if fd is None:
        yield
        return
    saved = termios.tcgetattr(fd)
    tty.setcbreak(fd)
    try:
        yield
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)


def typed(fd, timeout):
    """The keys pressed on `fd` within `timeout` seconds, returned as soon as
    any are; an empty list once the time is up, and for a terminal that has
    gone, after the time it would have waited."""
    readable, _, _ = select.select([fd], [], [], timeout)
    if not readable:
        return []
    data = os.read(fd, _READ_SIZE)
    if not data:
        time.sleep(timeout)
    return parse(data)


def parse(data):
    """The keys in `data`, read left to right, the longest sequence first; a
    byte that starts no known sequence is skipped."""
    keys, at = [], 0
    while at < len(data):
        size = _matched(data, at)
        if size:
            keys.append(_SEQUENCES[data[at:at + size]])
        at += size or 1
    return keys


def _matched(data, at):
    """How long the known sequence starting at `at` is, 0 for none."""
    for size in range(_LONGEST, 0, -1):
        if data[at:at + size] in _SEQUENCES:
            return size
    return 0
