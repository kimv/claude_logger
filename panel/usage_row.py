"""The frame's top row: how much of each subscription limit is used and when
it resets.

The readings arrive from Claude Code's status line, and each model's week from
a headless Claude Code, through the `usage_limits` table. Why those are the
sources, why a status line window's latest reset wins, why a model's week
draws its newest reading, and why a window nothing reported prints `null` are
in notes/features/telemetry/adrs/usageFromStatusLine.md.
"""

from collections import namedtuple

from panel import clock
from panel.ansi import GRAY, Style
from panel.panel_format import MISSING_VALUE, Cell, Marks, fit

Slot = namedtuple("Slot", "label limit_window newest_wins")

SLOTS = (Slot("session", "five_hour", False),
         Slot("week", "seven_day", False),
         Slot("Fable", "seven_day_fable", True))


def line(usage, width, unicode_safe=True, decorated=True):
    """The row for one tick's UsageReadings, cut to `width`: every slot's
    label, how much is used and when it resets, `null` for a slot with no
    reading; a cut row comes back undecorated, as every cut on a frame does."""
    marks = Marks(unicode_safe)
    style = Style(decorated=decorated)
    cells = [_slot(slot, reading, marks, style)
             for slot, reading in zip(SLOTS, current(usage))]
    plain = marks.separator.join(cell.plain for cell in cells)
    if len(plain) > width:
        return fit(Cell(plain, plain), width, marks).plain
    return style.paint(marks.separator, GRAY).join(
        cell.painted for cell in cells)


def current(usage):
    """Each slot's reading in slot order, None where nothing reported: a
    model's week its newest, since its source never repeats a stale figure,
    and a status line window the highest under its latest reset."""
    newest = {reading.limit_window: reading for reading in usage.newest}
    highest = latest(usage.live)
    return [(newest if slot.newest_wins else highest).get(slot.limit_window)
            for slot in SLOTS]


def latest(readings):
    """{window: its reading}, each window's latest reset kept: an earlier
    reset still live is a report from before the window rolled over."""
    current = {}
    for reading in readings:
        kept = current.get(reading.limit_window)
        if kept is None or reading.resets_at > kept.resets_at:
            current[reading.limit_window] = reading
    return current


def _slot(slot, reading, marks, style):
    """`session 23% ↻Sun 14:00`, label and reset grey and the figure plain, or
    a grey `session null` for a window nothing reported."""
    label = slot.label + " "
    if reading is None:
        text = label + MISSING_VALUE
        return Cell(text, style.paint(text, GRAY))
    figure = "{:.0f}%".format(reading.used_percentage)
    reset = " " + marks.resets + clock.reset_clock(reading.resets_at)
    return Cell(label + figure + reset,
                style.paint(label, GRAY) + figure + style.paint(reset, GRAY))
