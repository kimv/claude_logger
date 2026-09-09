"""Tests for panel.hyperlink: the three details that make OSC 8 work.

Each test names one of the failures the escape produced before it was written
this way — a link that broke apart on redraw, one that never closed, and one
terminated with BEL — so a regression says which detail went.
"""

from panel import hyperlink

URI = "file:///tmp/session-abc.html#main"
LINK_ID = "aaaa1111-bbbb-2222-cccc-333333333333"

_ST = "\033\\"
_BEL = "\a"


def G_a_link_W_it_is_wrapped_T_the_full_id_rides_in_the_id_parameter():
    assert "id=" + LINK_ID in hyperlink.wrap("0b69", URI, LINK_ID)


def G_a_link_W_it_is_wrapped_T_it_is_closed_again_explicitly():
    assert hyperlink.wrap("0b69", URI, LINK_ID).endswith("\033]8;;" + _ST)


def G_a_link_W_it_is_wrapped_T_both_sequences_end_with_st_and_not_bel():
    wrapped = hyperlink.wrap("0b69", URI, LINK_ID)
    assert wrapped.count(_ST) == 2
    assert _BEL not in wrapped


def G_painted_text_W_it_is_wrapped_T_the_colour_stays_inside_the_link():
    painted = "\033[38;5;10m0b69\033[0m"
    wrapped = hyperlink.wrap(painted, URI, LINK_ID)
    assert wrapped.index(URI) < wrapped.index(painted)
    assert wrapped.index(painted) < wrapped.rindex("\033]8;;")


def G_a_page_and_an_anchor_W_a_uri_is_asked_for_T_it_is_a_file_url():
    uri = hyperlink.uri_for("panel/db/panel.db", "main")
    assert uri.startswith("file:///")
    assert uri.endswith("#main")


def G_each_choice_W_wanted_is_asked_T_auto_alone_follows_the_terminal():
    assert hyperlink.wanted(hyperlink.ALWAYS, False) is True
    assert hyperlink.wanted(hyperlink.NEVER, True) is False
    assert hyperlink.wanted(hyperlink.AUTO, True) is True
    assert hyperlink.wanted(hyperlink.AUTO, False) is False
