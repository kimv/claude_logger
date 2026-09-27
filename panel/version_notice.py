"""The frame's line for each database of another schema version being written,
leading with what to do about the sessions it keeps off the panel; per
notes/features/telemetry/adrs/versionInFileName.md.
"""

from panel.ansi import YELLOW, Style
from panel.panel_format import Cell, Marks, fit

_NEWER = "Restart this panel: sessions on a newer release write {} instead"
_OLDER = ("Run /reload-plugins in sessions from before the update: they "
          "write {}")


def lines(others, width, unicode_safe=True, decorated=True):
    """One line per panel.other_versions.OtherVersion in `others`, cut to
    `width`; a cut line comes back undecorated, as every cut on a frame
    does."""
    marks = Marks(unicode_safe)
    style = Style(decorated=decorated)
    return [_line(other, width, marks, style) for other in others]


def _line(other, width, marks, style):
    """What to do about one database, in the colour of a warning."""
    sentence = _NEWER if other.is_newer else _OLDER
    text = sentence.format(other.file_name)
    if len(text) > width:
        return fit(Cell(text, text), width, marks).plain
    return style.paint(text, YELLOW)
