"""The terminal's mouse report: the escapes that turn it on and off while the
panel owns the pane, and what one report read off the keyboard means.

Mode 1000 has the terminal report a button's press and release, and mode 1006
writes each report as `ESC [ < button ; column ; row`, closed by `M` for a
press and `m` for a release, in decimal so a cell past column 223 still
arrives. Only a plain left press and a wheel notch mean anything here: shift,
meta or ctrl held leaves the press to the terminal, which opens a hyperlink on
Ctrl+click.
"""

import re
from collections import namedtuple

ON = "\033[?1000h\033[?1006h"
OFF = "\033[?1006l\033[?1000l"

Click = namedtuple("Click", "column row")

WHEEL_UP = "wheel up"
WHEEL_DOWN = "wheel down"

_REPORT = re.compile(rb"\033\[<([0-9;]*)([Mm]?)")
_LEGACY = re.compile(rb"\033\[M.{3}", re.DOTALL)
_LEFT = 0
_WHEEL = {64: WHEEL_UP, 65: WHEEL_DOWN}


def report(data, at):
    """(how many bytes the mouse report starting at `at` takes, what it
    means): 0 and None where none starts, the whole report and None for one
    that means nothing here or was cut short. A report in the older format a
    terminal without mode 1006 sends, `ESC [ M` and three raw bytes, is
    taken whole and means nothing, so its bytes never read as keys."""
    legacy = _LEGACY.match(data, at)
    if legacy:
        return legacy.end() - at, None
    found = _REPORT.match(data, at)
    if not found:
        return 0, None
    return found.end() - at, _meaning(*found.groups())


def _meaning(fields, final):
    """A zero-based Click for a plain left press, WHEEL_UP or WHEEL_DOWN for a
    wheel notch, None for any other report and for one not three numbers and
    a final byte."""
    numbers = fields.split(b";")
    if final != b"M" or len(numbers) != 3 or not all(numbers):
        return None
    button, column, row = (int(number) for number in numbers)
    if button == _LEFT and column and row:
        return Click(column - 1, row - 1)
    return _WHEEL.get(button)
