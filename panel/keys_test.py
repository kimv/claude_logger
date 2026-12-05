"""Tests for panel.keys: which bytes are which key, and reading them off a
terminal that echoes nothing while the panel has it."""

import os
import pty
import termios
import time

import pytest

from panel import keys


@pytest.fixture
def terminal():
    """(the end a person types into, the end the panel reads), closed after."""
    person, panel_end = pty.openpty()
    yield person, panel_end
    os.close(person)
    os.close(panel_end)


@pytest.mark.parametrize("typed, key", (
    (b"\033[A", keys.UP), (b"\033OA", keys.UP), (b"k", keys.UP),
    (b"\033[B", keys.DOWN), (b"\033OB", keys.DOWN), (b"j", keys.DOWN),
    (b"\033[5~", keys.PAGE_UP), (b"\033[6~", keys.PAGE_DOWN),
    (b"\033[H", keys.HOME), (b"\033OH", keys.HOME), (b"\033[1~", keys.HOME),
    (b"\033[F", keys.END), (b"\033OF", keys.END), (b"\033[4~", keys.END)))
def G_one_key_W_parse_T_named(typed, key):
    assert keys.parse(typed) == [key]


def G_a_wheel_notch_in_one_read_W_parse_T_a_key_per_arrow():
    assert keys.parse(b"\033[B\033[B\033[B") == [keys.DOWN] * 3


def G_keys_the_panel_does_not_take_W_parse_T_skipped_and_the_rest_kept():
    assert keys.parse(b"x\033[1;5A\033[6~q") == [keys.PAGE_DOWN]


def G_a_key_pressed_W_typed_T_returned_at_once(terminal):
    person, panel_end = terminal
    with keys.unechoed(panel_end):
        os.write(person, b"\033[B")
        started = time.monotonic()
        assert keys.typed(panel_end, 5) == [keys.DOWN]
    assert time.monotonic() - started < 1


def G_nothing_pressed_W_typed_T_none_once_the_time_is_up(terminal):
    _, panel_end = terminal
    assert keys.typed(panel_end, 0.05) == []


def G_the_terminal_W_unechoed_T_nothing_echoed_and_put_back_after(terminal):
    _, panel_end = terminal
    found = termios.tcgetattr(panel_end)
    with keys.unechoed(panel_end):
        local = termios.tcgetattr(panel_end)[3]
        assert not local & (termios.ECHO | termios.ICANON)
        assert local & termios.ISIG
    assert termios.tcgetattr(panel_end) == found


def G_the_block_raises_W_unechoed_T_the_terminal_is_still_put_back(terminal):
    _, panel_end = terminal
    found = termios.tcgetattr(panel_end)
    with pytest.raises(KeyboardInterrupt):
        with keys.unechoed(panel_end):
            raise KeyboardInterrupt
    assert termios.tcgetattr(panel_end) == found


def G_no_terminal_W_unechoed_T_the_block_runs_untouched():
    with keys.unechoed(None):
        ran = True
    assert ran
