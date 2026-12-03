"""Tests for panel.ansi: the codes, paint, and the plain/painted switch."""

from panel import ansi


def G_text_W_paint_T_wrapped_in_the_colour_and_closed_with_a_reset():
    assert ansi.paint("x", ansi.RED) == "\033[38;5;9mx\033[0m"


def G_the_frame_colours_W_read_T_the_256_codes_the_panel_uses():
    codes = [colour.split(";")[-1].rstrip("m")
             for colour in (ansi.RED, ansi.GRAY, ansi.DARK_BROWN, ansi.GREEN,
                            ansi.DARK_GREEN, ansi.YELLOW, ansi.CYAN)]
    assert codes == ["9", "244", "94", "10", "28", "11", "14"]


def G_the_plain_style_W_paint_T_the_text_comes_back_untouched():
    assert ansi.PLAIN.paint("x", ansi.GREEN) == "x"
    assert not ansi.PLAIN.decorated


def G_the_painted_style_W_paint_T_paints_as_the_module_does():
    assert ansi.PAINTED.paint("x", ansi.GREEN) == ansi.paint("x", ansi.GREEN)
    assert ansi.PAINTED.decorated


def G_a_style_built_by_hand_W_paint_T_follows_its_own_switch():
    assert ansi.Style(decorated=False).paint("x", ansi.GRAY) == "x"
    assert "\033" in ansi.Style(decorated=True).paint("x", ansi.GRAY)
