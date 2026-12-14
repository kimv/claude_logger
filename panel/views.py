"""Which display the pane shows — the panel's frame, or one session's
subagent stats — switched by a click and kept from tick to tick;
notes/features/telemetry/adrs/contextClickOpensStats.md.
"""

from panel import mouse, scroll, stats_format, tree
from panel.panel_format import Frame


class Views:
    """The pane's display, kept between ticks: the frame scrolled as far as
    it was, and the session whose stats show in its place, None for none."""

    def __init__(self, unicode_safe=True, decorated=True):
        self.picked = None
        self._scroll = scroll.Scroll(unicode_safe, decorated)
        self._drawn_as = (unicode_safe, decorated)
        self._frame = Frame([], [])
        self._polls = {}

    def show(self, frame, polls, size):
        """The lines to paint of a new tick: its `frame`, drawn from `polls`,
        as the pane of `size` shows it, or the picked session's stats while
        that session is still polled."""
        self._frame, self._polls = frame, dict(polls)
        if self.picked not in self._polls:
            self.picked = None
        self._scroll.show(frame.lines, size)
        return self.lines()

    def lines(self):
        """What the pane shows now: the picked session's stats, their read
        shares over every read the poll carries, uncut by a compaction as the
        frame's totals are, otherwise the frame's window."""
        if self.picked is None:
            return self._scroll.lines()
        poll = self._polls[self.picked]
        return stats_format.lines(tree.build(self.picked, poll),
                                  *self._scroll.size, *self._drawn_as,
                                  reads=poll.reads)

    def press(self, typed):
        """Acts on each key and click in `typed`; whether the lines on
        screen changed."""
        changed = False
        for event in typed:
            if isinstance(event, mouse.Click):
                changed = self._clicked(event) or changed
            elif self.picked is None:
                changed = self._scroll.press([event]) or changed
        return changed

    def _clicked(self, click):
        """Opens the stats of the session whose `ctx` was clicked, or from
        the stats goes back on a click on their first line; whether the
        display switched."""
        if self.picked is not None:
            if click.row != stats_format.BACK_ROW:
                return False
            self.picked = None
            return True
        self.picked = _session_at(self._frame.targets,
                                  self._scroll.line_at(click.row),
                                  click.column)
        return self.picked is not None


def _session_at(targets, line, column):
    """The session whose `ctx` cells hold this cell of the frame, or None."""
    return next((target.session_id for target in targets
                 if target.line == line
                 and target.start <= column < target.end), None)
