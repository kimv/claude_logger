"""The six colours the panel paints in, the one way to paint, and the switch
that leaves a frame plain when it is not going to a screen.

256-colour codes: 9 is the theme's bright red, 244 a mid grey readable on
light and dark, 94 a dark brown, 10 the theme's bright green, 28 a green one
step down from it, 11 the theme's bright yellow.
"""

_RESET = "\033[0m"
RED = "\033[38;5;9m"
GRAY = "\033[38;5;244m"
DARK_BROWN = "\033[38;5;94m"
GREEN = "\033[38;5;10m"
DARK_GREEN = "\033[38;5;28m"
YELLOW = "\033[38;5;11m"


def paint(text, color):
    """Wrap text in an ANSI colour, closing it again with a reset."""
    return "{}{}{}".format(color, text, _RESET)


class Style:
    """Whether a frame is drawn for a screen, and so whether to paint it;
    stated once rather than as a flag threaded through every call."""

    def __init__(self, decorated=True):
        self.decorated = decorated

    def paint(self, text, color):
        return paint(text, color) if self.decorated else text


PLAIN = Style(decorated=False)
PAINTED = Style(decorated=True)
