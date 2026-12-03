"""The eleven colours the panel paints in, the two ways to decorate a run of
text, and the switch that leaves a frame plain when it is not going to a
screen.

Colour and hyperlink are both decoration and both hang off one Style, so a
frame's escapes are turned on and off in one place rather than by a flag
threaded through every call.

256-colour codes: 9 is the theme's bright red, 244 a mid grey readable on
light and dark, 94 a dark brown, 10 the theme's bright green, 28 a green one
step down from it, 11 the theme's bright yellow, 14 the theme's bright cyan,
which no other line wears. The four model colours are picked to part from
each other at a glance and to sit on either background: 135 a purple, 39 a
blue, 208 an orange, 170 a pink.
"""

from panel import hyperlink

_RESET = "\033[0m"
RED = "\033[38;5;9m"
GRAY = "\033[38;5;244m"
DARK_BROWN = "\033[38;5;94m"
GREEN = "\033[38;5;10m"
DARK_GREEN = "\033[38;5;28m"
YELLOW = "\033[38;5;11m"
PURPLE = "\033[38;5;135m"
BLUE = "\033[38;5;39m"
ORANGE = "\033[38;5;208m"
PINK = "\033[38;5;170m"
CYAN = "\033[38;5;14m"


def paint(text, color):
    """Wrap text in an ANSI colour, closing it again with a reset."""
    return "{}{}{}".format(color, text, _RESET)


class Style:
    """Whether a frame is drawn for a screen, and so whether to paint it and
    whether its ids link; stated once rather than threaded through every call.

    `page_path` is the click-through page an id opens, or None for a frame
    whose ids are plain text.
    """

    def __init__(self, decorated=True, page_path=None):
        self.decorated = decorated
        self.page_path = page_path

    def paint(self, text, color):
        return paint(text, color) if self.decorated else text

    def for_page(self, page_path):
        """This style with its ids linking into `page_path` instead: one
        frame stacks several sessions and each links into its own page."""
        return Style(decorated=self.decorated, page_path=page_path)

    def linked(self, painted, link_id, anchor):
        """`painted` made clickable to its section of the page, unchanged
        when there is no page; the colour stays inside the link."""
        if not self.page_path:
            return painted
        return hyperlink.wrap(painted,
                              hyperlink.uri_for(self.page_path, anchor),
                              link_id)


PLAIN = Style(decorated=False)
PAINTED = Style(decorated=True)
