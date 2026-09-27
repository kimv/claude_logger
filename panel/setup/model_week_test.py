"""Tests for panel.setup.model_week: the opt-in turned on and off, and what
each report tells the user is read and sent."""

import os

from panel import config, options
from panel.setup import model_week

URL = "https://api.anthropic.com/api/oauth/usage"


def G_a_new_machine_W_report_T_off_and_how_it_is_turned_on():
    state, how = model_week.report()
    assert state.startswith("model week: off. ")
    assert "not read and nothing is sent" in state
    assert how.startswith("  --model-week on ")


def G_a_new_machine_W_report_T_the_way_on_says_what_is_read_and_sent_where():
    how = model_week.report()[1]
    assert "reads Claude Code's OAuth token" in how
    assert "sends it to Anthropic, at {},".format(URL) in how
    assert "does not document" in how


def G_a_new_machine_W_report_T_nothing_is_written():
    model_week.report()
    assert not os.path.lexists(config.home_path())


def G_a_new_machine_W_turned_on_T_on_and_the_line_says_what_is_sent_where():
    [line] = model_week.turn(model_week.ON)
    assert options.is_on(options.MODEL_WEEK)
    assert line.startswith("model week: on. ")
    assert "reads Claude Code's OAuth token" in line
    assert "sends it to Anthropic, at {},".format(URL) in line


def G_the_model_week_on_W_report_T_the_line_a_turn_on_gave_and_no_other():
    turned = model_week.turn(model_week.ON)
    assert model_week.report() == turned


def G_the_model_week_on_W_turned_off_T_off_and_said():
    model_week.turn(model_week.ON)
    [line] = model_week.turn(model_week.OFF)
    assert not options.is_on(options.MODEL_WEEK)
    assert line.startswith("model week: off. ")


def G_a_choice_that_is_neither_W_turn_T_off():
    model_week.turn(model_week.ON)
    model_week.turn("ON")
    assert not options.is_on(options.MODEL_WEEK)


def G_the_model_week_on_W_forget_T_off_and_said():
    model_week.turn(model_week.ON)
    [line] = model_week.forget()
    assert not options.is_on(options.MODEL_WEEK)
    assert line.startswith("model week: off. ")


def G_the_model_week_never_on_W_forget_T_no_line_and_nothing_written():
    assert model_week.forget() == []
    assert not os.path.lexists(config.home_path())


def G_the_choices_W_read_T_on_and_off_under_the_flag_the_reports_name():
    assert model_week.CHOICES == ("on", "off")
    assert model_week.FLAG == "--model-week"
