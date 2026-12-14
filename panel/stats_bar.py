"""One group's bar on the stats view's shared scale, and the labels over it:
which cell a context falls in, the box plot drawn from a group's five
figures, a grey tick wherever a context window falls, and the header text
labelling 0, the windows, the midpoint and the maximum. Every mark and label
takes its cell from cell_of, so the rows and the header cannot disagree.

No subagent's context window is recorded, so the windows are fixed at 200k
and 1M: notes/features/telemetry/adrs/contextClickOpensStats.md.
"""

from collections import namedtuple

from panel import model_word, subagent_stats
from panel.ansi import GRAY, PLAIN
from panel.panel_format import MISSING_VALUE, Cell
from panel.short_number import short

Glyphs = namedtuple("Glyphs", "low whisker high box median tick")
GLYPHS = Glyphs("├", "─", "┤", "█", "┃", "┊")
ASCII_GLYPHS = Glyphs("|", "-", "|", "=", "#", ":")
WINDOWS = (200_000, 1_000_000)

_BLANK = Cell(" ", " ")
_ZERO = "0"


def bar(group, scale, cells, glyphs=GLYPHS, style=PLAIN):
    """A group's bar `cells` wide from 0 to `scale`: its box_plot, and a
    grey tick in each cell a window inside the scale falls in that the box
    plot leaves blank; grey `null` alone when nothing was measured."""
    plot = box_plot(group, scale, cells, glyphs, style)
    if group.median is None:
        return plot
    low = cell_of(group.smallest, scale, cells)
    marks = _ticks(scale, cells, glyphs.tick, style)
    marks[low:len(plot.plain)] = [Cell(plot.plain[low:], plot.painted[low:])]
    return Cell("".join(mark.plain for mark in marks).rstrip(),
                "".join(mark.painted for mark in marks).rstrip())


def box_plot(group, scale, cells, glyphs=GLYPHS, style=PLAIN):
    """One subagent_stats.Group on a bar `cells` wide running from 0 to
    `scale`, in the family's colour after blanks up to its smallest
    context's cell: whiskers out to its smallest and largest context, the box
    over them from quartile to quartile, the median marked in the box, and
    grey `null` when nothing was measured."""
    if group.median is None:
        return _grey(MISSING_VALUE, style)
    low, lower, median, upper, high = (
        cell_of(value, scale, cells)
        for value in subagent_stats.figures(group))
    marks = [glyphs.whisker] * (high - low + 1)
    marks[0], marks[-1] = glyphs.low, glyphs.high
    marks[lower - low:upper - low + 1] = [glyphs.box] * (upper - lower + 1)
    marks[median - low] = glyphs.median
    drawn = "".join(marks)
    color = model_word.of(group.family)[1]
    return Cell(" " * low + drawn, " " * low + style.paint(drawn, color))


def cell_of(value, scale, cells):
    """Which of `cells` a context falls in, 0 at the first and `scale` at the
    last; a scale of 0 puts everything in the first."""
    if scale <= 0:
        return 0
    return min(cells - 1, int(value * (cells - 1) / scale + 0.5))


def scale_labels(scale, cells):
    """The text over a bar `cells` wide: `0` at its first cell, the scale's
    maximum ending at its last, then each window inside the scale and half
    the scale, rounded as the figures are, centred over the cell a context
    of that size is drawn in, so a window's label wins over the midpoint's
    where the two collide."""
    text = _ZERO + short(scale).rjust(cells - len(_ZERO))
    for value in _inside(scale) + [round(scale / 2)]:
        text = _placed(text, short(value), cell_of(value, scale, cells))
    return text


def _ticks(scale, cells, glyph, style):
    """A bar's `cells` cells, blank but for a grey `glyph` in each a window
    inside `scale` falls in."""
    marks = [_BLANK] * cells
    for window in _inside(scale):
        marks[cell_of(window, scale, cells)] = _grey(glyph, style)
    return marks


def _inside(scale):
    """The windows no larger than `scale`, the smallest first."""
    return [window for window in WINDOWS if window <= scale]


def _placed(text, label, cell):
    """`text` with `label` centred over `cell`, or unchanged where a blank
    would not stand between it and a label already there."""
    start = cell - len(label) // 2
    end = start + len(label)
    if start < 1 or text[start - 1:end + 1] != " " * (len(label) + 2):
        return text
    return text[:start] + label + text[end:]


def _grey(text, style):
    return Cell(text, style.paint(text, GRAY))
