"""The rows `--search` lists, one per recorded session: when it last logged,
its label, then its context, compactions and subagents, in the frame's colours;
notes/features/telemetry/adrs/searchPicksSession.md.
"""

from panel import clock
from panel.ansi import DARK_BROWN, DARK_GREEN, GRAY, GREEN, Style
from panel.panel_format import (PAIR_SEPARATOR, Cell, Marks, fit, last4,
                                number)
from panel.short_number import short

_GUTTER = "  "
_MIN_LABEL_WIDTH = 12


def lines(sessions, width, unicode_safe=True, decorated=False):
    """One line per RecentSession, numbered from 1 and never wider than
    `width`: a narrow pane drops figures from the right, then cuts names."""
    marks, style = Marks(unicode_safe), Style(decorated)
    heads = _aligned([_head(place, session, style)
                      for place, session in enumerate(sessions, start=1)])
    labels = [_label_text(session) for session in sessions]
    columns = [_aligned(column) for column in zip(
        *(_figures(session, marks, style) for session in sessions))]
    room, kept = _fitted(heads, labels, columns, width)
    cut = [_label(text, room, marks, style) for text in labels]
    return [fit(_joined(row), width, marks).painted.rstrip()
            for row in zip(heads, _padded(cut), *kept)]


def _head(place, session, style):
    """The number to type, then when the session last logged in grey."""
    typed = "{:>3}".format(place) + _GUTTER
    heard = clock.footer_clock(session.last_at)
    return Cell(typed + heard, typed + style.paint(heard, GRAY))


def _label_text(session):
    """`0ccf/notes`, or the id's tail alone for a session with no name."""
    if session.name is None:
        return last4(session.session_id)
    return last4(session.session_id) + PAIR_SEPARATOR + session.name


def _label(text, room, marks, style):
    """The label cut to `room` first and painted after, as the session's line
    on a frame is: green either side of a brown separator."""
    plain = fit(Cell(text, text), room, marks).plain
    tail, separator, name = plain.partition(PAIR_SEPARATOR)
    painted = [style.paint(part, color) for part, color in (
        (tail, GREEN), (separator, DARK_BROWN), (name, GREEN)) if part]
    return Cell(plain, "".join(painted))


def _figures(session, marks, style):
    """A session's three figures, the ones a narrow pane keeps longest
    first."""
    return (_context(session.context, style),
            _compactions(session.compactions, marks, style),
            _subagents(session.subagents, style))


def _context(tokens, style):
    """`383.4k ctx`, the main thread's, or `null ctx` when never measured."""
    figure = number(tokens, 0, style)
    return Cell(figure.plain + " ctx",
                figure.painted + " " + style.paint("ctx", GRAY))


def _compactions(count, marks, style):
    """`compacted 2×`, all of it grey for a session that never did."""
    word, figure = "compacted", short(count) + marks.times
    shown = figure if count else style.paint(figure, GRAY)
    return Cell(word + " " + figure, style.paint(word, GRAY) + " " + shown)


def _subagents(count, style):
    """`8 subagents`, the figure in the green of a subagent's id and grey for
    none; `1 subagent` is padded so the words line up."""
    figure, word = short(count), "subagent" if count == 1 else "subagents"
    pad = " " * (len("subagents") - len(word))
    return Cell(figure + " " + word + pad,
                style.paint(figure, DARK_GREEN if count else GRAY) + " "
                + style.paint(word, GRAY) + pad)


def _fitted(heads, labels, columns, width):
    """(the labels' width, the columns kept): as many columns, from the left,
    as leave the labels what they need or _MIN_LABEL_WIDTH."""
    widest = max(map(len, labels), default=0)
    for count in range(len(columns), -1, -1):
        kept = columns[:count]
        room = width - sum(len(column[0].plain) + len(_GUTTER)
                           for column in [heads] + kept)
        if room >= min(widest, _MIN_LABEL_WIDTH):
            break
    return max(0, min(widest, room)), kept


def _aligned(cells):
    """One column's cells, right aligned to its widest."""
    widest = max(len(cell.plain) for cell in cells)
    return [Cell(" " * (widest - len(cell.plain)) + cell.plain,
                 " " * (widest - len(cell.plain)) + cell.painted)
            for cell in cells]


def _padded(cells):
    """The labels, left aligned to the widest one."""
    widest = max(len(cell.plain) for cell in cells)
    return [Cell(cell.plain + " " * (widest - len(cell.plain)),
                 cell.painted + " " * (widest - len(cell.plain)))
            for cell in cells]


def _joined(cells):
    """One row's cells as one, a gutter between neighbours."""
    return Cell(_GUTTER.join(cell.plain for cell in cells).rstrip(),
                _GUTTER.join(cell.painted for cell in cells))
