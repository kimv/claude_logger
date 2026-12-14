"""The stats view of one session: the way back to the panel, the session's own
line, how many subagents it ran, and a row per model family and effort with
its bar on one scale shared by every row, as panel/stats_bar.py draws it,
ending with the group's share of the session's read characters, how many of
its contexts went unmeasured and how many of its subagents compacted.

Never wider or taller than the pane; measured on plain text and painted
afterwards, as panel/panel_format.py draws a frame. Row BACK_ROW is always the
way back, since a click there is what leaves the view, and a click on a
group's row lists its subagents.
"""

from collections import namedtuple

from panel import model_word, stats_bar, subagent_stats
from panel.ansi import DARK_BROWN, GRAY, GREEN, Style
from panel.panel_format import (MISSING_VALUE, NAME_LIMIT, PAIR_SEPARATOR,
                                Cell, Frame, Marks, fit, last4, number)
from panel.short_number import short
from panel.values import UNKNOWN_AGENT_NAME

BACK_ROW = 0
BACK_LINE = "← back to the panel"
ASCII_BACK_LINE = "<- back to the panel"

GroupTarget = namedtuple("GroupTarget", "line start end key")

_View = namedtuple("_View", "width marks glyphs style")
_Row = namedtuple("_Row", "group label count figures read ends")
_Tail = namedtuple("_Tail", "figure read ends")
_Layout = namedtuple("_Layout", "label count bar tail scale")

_EMPTY = Cell("", "")
_GUTTER = Cell("  ", "  ")
_NO_TAIL = _Tail(0, 0, ())
_MIN_BAR = 10
_MAX_BAR = 60
_FIGURE_HEADS = ("min", "q1", "med", "q3", "max")
_MEDIAN = _FIGURE_HEADS.index("med")
_CONTEXT = "ctx"
_EFFORT_LETTERS = 3
_SUBAGENTS = "{} subagent{}"
_NO_SUBAGENTS = "no subagents"
_NULLS = "{} " + MISSING_VALUE
_COMPACTED = "{} compacted"
_READ = "read"
_PERCENT = "{}%"
_EDGES = {0: "<1%", 100: ">99%"}


def lines(tree, width, height, unicode_safe=True, decorated=True, reads=()):
    """The lines of the view `laid_out` draws."""
    return laid_out(tree, width, height, unicode_safe, decorated, reads).lines


def laid_out(tree, width, height, unicode_safe=True, decorated=True,
             reads=()):
    """The view of one panel.tree.Tree as a panel_format.Frame of at most
    `height` lines no wider than `width`, the back line first even at a
    height of one, and a GroupTarget per group row left on it spanning the
    row as drawn, label to end; `unicode_safe` False draws ASCII marks,
    `decorated` False no colour, and `reads`, every read the session made,
    give each group its share of their characters."""
    view = _View(width, Marks(unicode_safe),
                 stats_bar.GLYPHS if unicode_safe else stats_bar.ASCII_GLYPHS,
                 Style(decorated=decorated))
    back = BACK_LINE if unicode_safe else ASCII_BACK_LINE
    drawn = [(_grey(back, view.style), None),
             (session_line(tree, view.marks, view.style), None)]
    drawn.extend(_body(tree, reads, view))
    kept = [(fit(cell, width, view.marks), key)
            for cell, key in drawn[:max(height, 0)]]
    return Frame([cell.painted for cell, _ in kept],
                 [GroupTarget(line, 0, len(cell.plain), key)
                  for line, (cell, key) in enumerate(kept)
                  if key is not None])


def session_line(tree, marks, style):
    """The session as the frame names it, id tail and name in green, then the
    main agent's own context and its grey unit."""
    text = last4(tree.session_id)
    return _joined([Cell(text, style.paint(text, GREEN)),
                    _name(tree.session_name, marks, style), _GUTTER,
                    number(tree.main_context, 0, style), Cell(" ", " "),
                    _grey(_CONTEXT, style)])


def _name(name, marks, style):
    """`/name` after the id as panel_format draws it, cut to NAME_LIMIT;
    nothing for a NULL and for UNKNOWN_AGENT_NAME alike."""
    if not name or name == UNKNOWN_AGENT_NAME:
        return _EMPTY
    cut = fit(Cell(name, name), NAME_LIMIT, marks).plain
    return Cell(PAIR_SEPARATOR + cut,
                style.paint(PAIR_SEPARATOR, DARK_BROWN)
                + style.paint(cut, GREEN))


def _body(tree, reads, view):
    """The subagent count and the table under it, or a grey `no subagents`
    in place of both; each line beside the group key it is the row of, None
    for the rest."""
    total = subagent_stats.total(tree)
    if not total:
        return [(_grey(_NO_SUBAGENTS, view.style), None)]
    text = _SUBAGENTS.format(short(total), "" if total == 1 else "s")
    return [(Cell(text, text), None)] + _table(
        subagent_stats.groups(tree, reads), view)


def _table(groups, view):
    """A blank line, the scale's header wherever a bar is drawn, and a row
    per group beside its key, every row laid out alike."""
    rows = [_row(group, view.style) for group in groups]
    layout = _layout(rows, _scale(groups), view.width)
    header = [_header(layout, view.style)] if layout.bar else []
    return [(cell, None) for cell in [_EMPTY] + header] + [
        (_group_line(row, layout, view), subagent_stats.group_key(row.group))
        for row in rows]


def _scale(groups):
    """The largest context any group measured: the bar's right edge."""
    return max((group.largest for group in groups
                if group.largest is not None), default=0)


def _row(group, style):
    """A group's cells that do not depend on the layout, the grey counts
    that end it in the order they are drawn."""
    count = short(group.count)
    ends = (_counted(_NULLS, group.unmeasured, style),
            _counted(_COMPACTED, group.compacted, style))
    return _Row(group, label(group.family, group.effort, style),
                Cell(count, count), _figures(group),
                _share(group.read_share, style), ends)


def _figures(group):
    """A group's five figure cells; one measured context, all five figures
    alike, prints once under `med`, the other four cells blank."""
    cells = [_figure(value) for value in subagent_stats.figures(group)]
    if group.count - group.unmeasured != 1:
        return cells
    return [cell if index == _MEDIAN else _EMPTY
            for index, cell in enumerate(cells)]


def label(family, effort, style):
    """A group's label: the family's two letters in its colour, then grey
    `/eff` cut to three letters as the frame writes it, and nothing for no
    effort."""
    word, color = model_word.of(family)
    painted = style.paint(word, color)
    if not effort:
        return Cell(word, painted)
    text = PAIR_SEPARATOR + effort[:_EFFORT_LETTERS]
    return Cell(word + text, painted + style.paint(text, GRAY))


def _figure(value):
    """A context figure in short form; nothing for one never measured."""
    return _EMPTY if value is None else Cell(short(value), short(value))


def _share(share, style):
    """A share of the session's read characters as a whole percent, rounded
    as the figures are, `<1%` or `>99%` where that would print 0% or 100%
    for a share that is neither; grey `null` for no share."""
    if share is None:
        return _grey(MISSING_VALUE, style)
    percent = round(share * 100)
    text = _PERCENT.format(percent)
    if percent in _EDGES and percent != share * 100:
        text = _EDGES[percent]
    return Cell(text, text)


def _counted(template, count, style):
    """Grey `N null` or `N compacted` as `template` words it; nothing for
    a count of 0."""
    if not count:
        return _EMPTY
    return _grey(template.format(short(count)), style)


def _layout(rows, scale, width):
    """Column widths inside `width`, the bar taking the room left up to
    _MAX_BAR; the tail of figures, share and counts drops whole first, then
    the bar once under _MIN_BAR."""
    label = _widest(row.label for row in rows)
    count = _widest(row.count for row in rows)
    head = label + count + 2 * len(_GUTTER.plain)
    for tail in (_tail_layout(rows), _NO_TAIL):
        room = width - head - _tail_width(tail)
        if room >= _MIN_BAR:
            return _Layout(label, count, min(room, _MAX_BAR), tail, scale)
    return _Layout(label, count, 0, _NO_TAIL, scale)


def _tail_layout(rows):
    """The widths of the figure columns, of the share's, 0 where no group
    has a share to print, and of each count's column."""
    figure = max(_widest(cell for row in rows for cell in row.figures),
                 max(len(head) for head in _FIGURE_HEADS))
    shared = any(row.group.read_share is not None for row in rows)
    read = max(_widest(row.read for row in rows), len(_READ)) if shared else 0
    ends = tuple(_widest(column)
                 for column in zip(*(row.ends for row in rows)))
    return _Tail(figure, read, ends)


def _tail_width(tail):
    """What a _Tail's columns take, gutters in; a column of 0 takes
    nothing, so _NO_TAIL takes nothing at all."""
    columns = (tail.figure,) * len(_FIGURE_HEADS) + (tail.read,) + tail.ends
    return sum(len(_GUTTER.plain) + size for size in columns if size)


def _header(layout, style):
    """The scale's labels in grey over the bar and the figure columns' names
    over them, nothing over the label and the count."""
    bar = _grey(stats_bar.scale_labels(layout.scale, layout.bar), style)
    cells = [_left(_EMPTY, layout.label), _GUTTER,
             _left(_EMPTY, layout.count), _GUTTER, bar]
    if layout.tail.figure:
        cells += _tail([_grey(head, style) for head in _FIGURE_HEADS],
                       _grey(_READ, style), (), layout.tail)
    return _joined(cells)


def _group_line(row, layout, view):
    """One group's row: its label, its count, then its bar and its tail
    wherever the layout kept them."""
    cells = [_left(row.label, layout.label), _GUTTER,
             _right(row.count, layout.count)]
    if layout.bar:
        cells += [_GUTTER, _left(stats_bar.bar(row.group, layout.scale,
                                               layout.bar, view.glyphs,
                                               view.style), layout.bar)]
    if layout.tail.figure:
        cells += _tail(row.figures, row.read, row.ends, layout.tail)
    return _joined(cells)


def _tail(figures, read, ends, tail):
    """The figures right-aligned in their fixed columns, the share
    right-aligned in its own wherever a group has one, then each count
    left-aligned in a column of its own wherever any row has one."""
    cells = []
    for figure in figures:
        cells += [_GUTTER, _right(figure, tail.figure)]
    if tail.read:
        cells += [_GUTTER, _right(read, tail.read)]
    for end, size in zip(ends, tail.ends):
        if size:
            cells += [_GUTTER, _left(end, size)]
    return cells


def _left(cell, size):
    pad = " " * (size - len(cell.plain))
    return Cell(cell.plain + pad, cell.painted + pad)


def _right(cell, size):
    pad = " " * (size - len(cell.plain))
    return Cell(pad + cell.plain, pad + cell.painted)


def _joined(cells):
    """Cells as one line, the padding trailing it stripped."""
    return Cell("".join(cell.plain for cell in cells).rstrip(),
                "".join(cell.painted for cell in cells).rstrip())


def _widest(cells):
    return max((len(cell.plain) for cell in cells), default=0)


def _grey(text, style):
    return Cell(text, style.paint(text, GRAY))
