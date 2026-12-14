"""Tests for panel.mouse: the escapes that turn the report on and off, and what
each report means once it is read off the keyboard."""

import pytest

from panel import mouse


def G_the_pane_taken_W_reporting_turned_on_T_press_tracking_then_sgr():
    assert mouse.ON == "\033[?1000h\033[?1006h"


def G_the_pane_given_back_W_reporting_turned_off_T_both_modes_in_reverse():
    assert mouse.OFF == "\033[?1006l\033[?1000l"


def G_a_left_press_W_report_T_its_whole_length_and_a_zero_based_click():
    assert mouse.report(b"\033[<0;5;3M", 0) == (9, mouse.Click(4, 2))


def G_a_left_press_far_into_a_wide_pane_W_report_T_every_digit_read():
    assert mouse.report(b"\033[<0;200;60M", 0) == (12, mouse.Click(199, 59))


def G_a_report_after_a_key_W_report_from_its_offset_T_read_there():
    assert mouse.report(b"j\033[<0;1;1M", 1) == (9, mouse.Click(0, 0))


@pytest.mark.parametrize("sent, meaning", (
    (b"\033[<64;5;3M", mouse.WHEEL_UP), (b"\033[<65;5;3M", mouse.WHEEL_DOWN)))
def G_a_wheel_notch_W_report_T_its_direction(sent, meaning):
    assert mouse.report(sent, 0) == (len(sent), meaning)


@pytest.mark.parametrize("sent", (
    b"\033[<0;5;3m", b"\033[<1;5;3M", b"\033[<2;5;3M", b"\033[<32;5;3M",
    b"\033[<4;5;3M", b"\033[<8;5;3M", b"\033[<16;5;3M",
    b"\033[<80;5;3M", b"\033[<81;5;3M", b"\033[<64;5;3m", b"\033[<0;0;3M"),
    ids=("release", "middle", "right", "drag", "shift", "meta", "ctrl",
         "ctrl wheel up", "ctrl wheel down", "wheel release", "column 0"))
def G_a_report_that_is_no_plain_click_or_notch_W_report_T_whole_and_nothing(
        sent):
    assert mouse.report(sent, 0) == (len(sent), None)


@pytest.mark.parametrize("sent", (
    b"\033[<0;5", b"\033[<0;5;", b"\033[<", b"\033[<;;M", b"\033[<0;5M"))
def G_a_report_cut_short_W_report_T_whole_and_nothing(sent):
    assert mouse.report(sent, 0) == (len(sent), None)


@pytest.mark.parametrize("sent", (b"\033[A", b"\033[1;5A", b"k", b"<0;5;3M"))
def G_no_report_W_report_T_nothing_taken(sent):
    assert mouse.report(sent, 0) == (0, None)
