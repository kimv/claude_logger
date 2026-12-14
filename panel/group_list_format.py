"""The list of one stats group's subagents: the way back to the stats, the
session's line as the stats view draws it, the group's label and how many
subagents it holds, a blank, then a line per subagent, the largest context
first and the unmeasured last.

A subagent's line is its id, name and compactions as the frame draws a
subagent's label, the id linking to its section of the session's page as the
frame's own does, then its context and grey unit in one column. Never wider
than the pane, and as long as the group: panel/scroll.py fits it to the
pane's height with the back line, row BACK_ROW, kept at the top;
notes/features/telemetry/adrs/contextClickOpensStats.md.
"""

from panel import stats_format, subagent_stats
from panel.ansi import GRAY, Style
from panel.panel_format import (Cell, Marks, agent_label, fit, fit_label,
                                number)
from panel.short_number import short

BACK_ROW = 0
BACK_LINE = "← back to the stats"
ASCII_BACK_LINE = "<- back to the stats"

_HEADING = "{} subagent{}, largest context first"
_CONTEXT = "ctx"
_GUTTER = "  "
_ID = 4
_NO_CONNECTORS = ""


def lines(tree, key, width, unicode_safe=True, decorated=True,
          page_path=None):
    """Every line of the list of the group `key` names in one
    panel.tree.Tree, none wider than `width`; `unicode_safe` False draws
    ASCII marks, `decorated` False no colour, and each id links into
    `page_path`, the page the frame's ids link into, None for no link."""
    marks = Marks(unicode_safe)
    style = Style(decorated=decorated, page_path=page_path)
    members = subagent_stats.members(tree, key)
    back = BACK_LINE if unicode_safe else ASCII_BACK_LINE
    drawn = [Cell(back, style.paint(back, GRAY)),
             stats_format.session_line(tree, marks, style),
             _heading(key, len(members), style), Cell("", "")]
    drawn.extend(_subagents(members, width, marks, style))
    return [fit(cell, width, marks).painted for cell in drawn]


def _heading(key, count, style):
    """The group's label as its stats row writes it, then how many
    subagents it holds and the order they follow in."""
    family, effort = key
    named = stats_format.label(family, effort, style)
    text = _GUTTER + _HEADING.format(short(count), "" if count == 1 else "s")
    return Cell(named.plain + text, named.painted + text)


def _subagents(members, width, marks, style):
    """A line per subagent: its label as the frame draws it, cut as the
    frame cuts one and padded to the widest, then its context right-aligned
    in one column; the label alone, cut to the pane, where the column would
    leave less than an id's width beside it."""
    labels = [agent_label(node, _NO_CONNECTORS, marks, style)
              for node in members]
    contexts = [number(node.context, 0, style) for node in members]
    figure = max((len(cell.plain) for cell in contexts), default=0)
    room = width - len(_GUTTER) - figure - len(" " + _CONTEXT)
    if room < _ID:
        return [fit_label(label, width, marks, style) for label in labels]
    room = min(room, max((_width(label) for label in labels), default=0))
    return [_line(fit_label(label, room, marks, style), room, context,
                  figure, style)
            for label, context in zip(labels, contexts)]


def _width(label):
    """What a frame Label takes uncut, its badge included."""
    return len(label.identity.plain + label.trailing.plain
               + label.badge.plain)


def _line(label, room, context, figure, style):
    """A fitted label padded to `room`, then the context right-aligned in a
    column `figure` wide and its grey unit."""
    pad = (" " * (room - len(label.plain)) + _GUTTER
           + " " * (figure - len(context.plain)))
    return Cell(label.plain + pad + context.plain + " " + _CONTEXT,
                label.painted + pad + context.painted + " "
                + style.paint(_CONTEXT, GRAY))
