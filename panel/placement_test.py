"""Tests for panel.placement: the main-thread and unplaceable truth tables."""

from panel import placement, values


def G_main_agent_id_W_is_main_thread_T_true():
    assert placement.is_main_thread(values.MAIN_AGENT_ID)


def G_subagent_hex_id_W_is_main_thread_T_false():
    assert not placement.is_main_thread("a1b2c3d4")


def G_null_agent_id_W_is_main_thread_T_false():
    assert not placement.is_main_thread(None)


def G_null_parent_W_is_unplaceable_T_true():
    assert placement.is_unplaceable(None)


def G_each_unresolved_marker_W_is_unplaceable_T_true():
    for marker in values.UNRESOLVED_PARENT_MARKERS:
        assert placement.is_unplaceable(marker)


def G_main_agent_parent_W_is_unplaceable_T_false():
    assert not placement.is_unplaceable(values.MAIN_AGENT_ID)


def G_real_parent_id_W_is_unplaceable_T_false():
    assert not placement.is_unplaceable("a1b2c3d4")
