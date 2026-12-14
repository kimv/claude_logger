"""Which lines of a frame taller than the pane are on screen: the footer kept
at the foot and any heading lines at the top, a grey line counting the lines
out of sight, the rest moved by the keys panel/keys.py reads;
notes/features/telemetry/adrs/searchPicksSession.md.
"""

import math

from panel import keys
from panel.ansi import GRAY, Style
from panel.panel_format import Cell, Marks, fit

_ABOVE = "↑ {} line{}"
_BELOW = "↓ {} line{}"
_ASCII_ABOVE = "^ {} line{}"
_ASCII_BELOW = "v {} line{}"
_FOOT = 2


class Scroll:
    """How far down its frame the pane shows, kept from frame to frame so a
    repaint leaves the person where they scrolled to.

    The frame's first `head` lines stay at the top and its last `foot` at the
    foot, the first of those giving way to the count of lines out of sight;
    with no `foot` the count takes a line of its own at the foot.
    """

    def __init__(self, unicode_safe=True, decorated=True, head=0,
                 foot=_FOOT):
        self.top = 0
        self.frame = []
        self.size = (0, 0)
        self._head, self._foot = head, foot
        self._marks = Marks(unicode_safe)
        self._words = ((_ABOVE, _BELOW) if unicode_safe
                       else (_ASCII_ABOVE, _ASCII_BELOW))
        self._style = Style(decorated=decorated)

    def show(self, frame, size):
        """The lines to paint of a new `frame` for a pane of `size`."""
        self.frame, self.size = frame, size
        self.top = self._clamped(self.top)
        return self.lines()

    def press(self, typed):
        """Moves by each key in `typed`; whether the lines on screen moved."""
        before = self.top
        for key in typed:
            self.top = self._clamped(self.top + self._step(key))
        return self.top != before

    def lines(self):
        """The frame as the pane shows it: whole when it fits, otherwise the
        heading, the lines from `top`, the count of those out of sight, then
        the footer."""
        room = self._room()
        if len(self.frame) <= self.size[1]:
            return self.frame
        if room < 1:
            return (self._heading() + self._footer())[:max(self.size[1], 0)]
        return (self._heading() + self._body()[self.top:self.top + room]
                + [self._out_of_sight(room)] + self._footer())

    def line_at(self, row):
        """Which line of the frame the pane shows on screen row `row`: the
        row itself when the frame fits or the row is the heading's, a line
        of the window otherwise, and None for the count, the footer and
        anything past them."""
        if len(self.frame) <= self.size[1]:
            return row if 0 <= row < len(self.frame) else None
        if 0 <= row < min(self._head, self.size[1]):
            return row
        if not self._head <= row < self._head + self._room():
            return None
        return self.top + row

    def _heading(self):
        return self.frame[:self._head]

    def _body(self):
        return self.frame[self._head:len(self.frame) - self._foot]

    def _footer(self):
        """The foot's lines past the one the count takes the place of."""
        if not self._foot:
            return []
        return self.frame[len(self.frame) - self._foot + 1:]

    def _room(self):
        """How many of the body's lines fit under the heading and over the
        count and the footer."""
        return self.size[1] - self._head - max(self._foot, 1)

    def _step(self, key):
        """How far a key moves the window: a line, a pane or all the way."""
        page = max(self._room(), 1)
        return {keys.UP: -1, keys.DOWN: 1, keys.PAGE_UP: -page,
                keys.PAGE_DOWN: page, keys.HOME: -math.inf,
                keys.END: math.inf}.get(key, 0)

    def _clamped(self, top):
        """`top` held between the first line and the last window that fills
        the room, so no key scrolls past either end, and at the first line
        for a frame that fits."""
        if len(self.frame) <= self.size[1]:
            return 0
        last = max(len(self._body()) - max(self._room(), 1), 0)
        return max(0, min(top, last))

    def _out_of_sight(self, room):
        """The grey line counting the lines above the window and below it,
        each only when there are some, cut to the pane."""
        below = len(self._body()) - self.top - room
        counts = [(words, count) for words, count
                  in zip(self._words, (self.top, below)) if count > 0]
        text = self._marks.separator.join(
            words.format(count, "" if count == 1 else "s")
            for words, count in counts)
        cut = fit(Cell(text, text), self.size[0], self._marks).plain
        return self._style.paint(cut, GRAY)
