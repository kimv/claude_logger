"""The colours a terminal line is painted in, and the one way to paint it.

Nine colours and paint(). log_format.py chose them and session_panel_format.py
reached into it for six, which made a rendering module the owner of a palette
two renderers share. Which colour a title or a level takes is still
log_format's decision; what the colours are is this module's.
"""

# 256 colour codes: 9 is the terminal theme's bright red, 244 a mid grey that
# stays readable on light and dark backgrounds, 94 a dark brown, 10 the theme's
# bright green, 28 a green dark enough to read as a step down from it, 16 a
# true black, 11 the theme's bright yellow, 208 an orange that sits between
# that yellow and the red without being mistaken for either, and 117 a light
# blue — pale enough to recede, which is what the debug lines want.
_ANSI_RESET = "\033[0m"
RED = "\033[38;5;9m"
GRAY = "\033[38;5;244m"
DARK_BROWN = "\033[38;5;94m"
GREEN = "\033[38;5;10m"
DARK_GREEN = "\033[38;5;28m"
BLACK = "\033[38;5;16m"
YELLOW = "\033[38;5;11m"
ORANGE = "\033[38;5;208m"
LIGHT_BLUE = "\033[38;5;117m"


def paint(text, color):
    """Wrap text in an ANSI colour, closing it again with a reset."""
    return "{}{}{}".format(color, text, _ANSI_RESET)
