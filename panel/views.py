"""Which display the pane shows — the panel's frame, one session's subagent
stats, or the list of one of their groups' subagents — switched by a click
and kept from tick to tick;
notes/features/telemetry/adrs/contextClickOpensStats.md.
"""

from panel import (group_list_format, mouse, scroll, stats_format,
                   subagent_stats, tree)
from panel.panel_format import Frame


class Views:
    """The pane's display, kept between ticks: the frame scrolled as far as
    it was, the session whose stats show in its place and the group of
    theirs whose subagents are listed, None for none, and how far down that
    list the pane shows."""

    def __init__(self, unicode_safe=True, decorated=True):
        self.picked = None
        self.group = None
        self._scroll = scroll.Scroll(unicode_safe, decorated)
        self._list = scroll.Scroll(unicode_safe, decorated,
                                   head=group_list_format.BACK_ROW + 1,
                                   foot=0)
        self._drawn_as = (unicode_safe, decorated)
        self._frame = Frame([], [])
        self._polls = {}

    def show(self, frame, polls, size):
        """The lines to paint of a new tick: its `frame`, drawn from `polls`,
        as the pane of `size` shows it, or the picked session's stats or
        their group's list while the tick still holds them."""
        self._frame, self._polls = frame, dict(polls)
        self._scroll.show(frame.lines, size)
        self._settle()
        return self.lines()

    def lines(self):
        """What the pane shows now: the listed group's subagents scrolled as
        far as they were, the picked session's stats, their read shares over
        every read the poll carries, uncut by a compaction as the frame's
        totals are, or otherwise the frame's window."""
        if self.picked is None:
            return self._scroll.lines()
        if self.group is None:
            return self._stats().lines
        return self._listed()

    def press(self, typed):
        """Acts on each key and click in `typed`; whether the lines on
        screen changed."""
        changed = False
        for event in typed:
            if isinstance(event, mouse.Click):
                changed = self._clicked(event) or changed
            else:
                changed = self._scrolled(event) or changed
        return changed

    def _settle(self):
        """Drops the picked session once no poll holds it, and the listed
        group once the session runs no subagent under it."""
        if self.picked not in self._polls:
            self.picked = None
        if self.group is not None and (
                self.picked is None
                or not subagent_stats.members(self._tree(), self.group)):
            self.group = None

    def _scrolled(self, key):
        """Moves the frame, or the list while one shows, by `key`; the stats
        do not scroll. Whether anything moved."""
        if self.picked is None:
            return self._scroll.press([key])
        if self.group is not None:
            return self._list.press([key])
        return False

    def _clicked(self, click):
        """Opens the stats of the session whose `ctx` was clicked, from the
        stats the list of the group whose row was, and from either goes back
        a display on a click on its back line; whether the display
        switched."""
        if self.picked is None:
            target = _hit(self._frame.targets,
                          self._scroll.line_at(click.row), click.column)
            self.picked = None if target is None else target.session_id
            return self.picked is not None
        if self.group is not None:
            return self._clicked_in_list(click)
        return self._clicked_in_stats(click)

    def _clicked_in_stats(self, click):
        """Back to the frame on the back line, or the list of the group whose
        row holds the cell; whether either happened."""
        if click.row == stats_format.BACK_ROW:
            self.picked = None
            return True
        target = _hit(self._stats().targets, click.row, click.column)
        if target is None:
            return False
        self.group = target.key
        self._list.top = 0
        self._listed()
        return True

    def _clicked_in_list(self, click):
        """Back to the stats on the list's back line, kept at the top however
        far it is scrolled; whether it went."""
        if self._list.line_at(click.row) != group_list_format.BACK_ROW:
            return False
        self.group = None
        return True

    def _tree(self):
        return tree.build(self.picked, self._polls[self.picked])

    def _stats(self):
        """The picked session's stats view, laid out for the pane."""
        poll = self._polls[self.picked]
        return stats_format.laid_out(tree.build(self.picked, poll),
                                     *self._scroll.size, *self._drawn_as,
                                     reads=poll.reads)

    def _listed(self):
        """The listed group's subagents as the pane shows them, each id
        linked into the page the frame's own ids link into."""
        page_path = (self._frame.pages or {}).get(self.picked)
        listed = group_list_format.lines(self._tree(), self.group,
                                         self._scroll.size[0],
                                         *self._drawn_as, page_path)
        return self._list.show(listed, self._scroll.size)


def _hit(targets, line, column):
    """The target whose cells hold this cell of a display, or None."""
    return next((target for target in targets
                 if target.line == line
                 and target.start <= column < target.end), None)
