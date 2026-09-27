"""Tests for panel.options: what counts as an option turned on, and the file
a choice is written to."""

import json
import os
import stat

import pytest

from panel import config, options

OTHER = "another_option"


def _write(text):
    os.makedirs(config.home_path(), exist_ok=True)
    with open(options.path(), "w", encoding="utf-8") as handle:
        handle.write(text)


def _written():
    with open(options.path(), encoding="utf-8") as handle:
        return json.load(handle)


def G_the_options_file_W_path_T_it_is_in_the_per_user_folder():
    assert options.path() == os.path.join(config.home_path(), "options.json")


def G_no_per_user_folder_W_is_on_T_off_and_nothing_is_written():
    assert not options.is_on(options.MODEL_WEEK)
    assert not os.path.lexists(config.home_path())


def G_an_option_turned_on_W_is_on_T_on():
    options.turn(options.MODEL_WEEK, True)
    assert options.is_on(options.MODEL_WEEK)
    assert _written() == {"model_week": True}


def G_an_option_turned_on_and_off_again_W_is_on_T_off():
    options.turn(options.MODEL_WEEK, True)
    options.turn(options.MODEL_WEEK, False)
    assert not options.is_on(options.MODEL_WEEK)
    assert _written() == {"model_week": False}


def G_one_option_turned_on_W_another_is_asked_about_T_off():
    options.turn(options.MODEL_WEEK, True)
    assert not options.is_on(OTHER)


@pytest.mark.parametrize("text", (
    '{"model_week": "true"}',
    '{"model_week": "on"}',
    '{"model_week": 1}',
    '{"model_week": null}',
    '{"model_week": {"on": true}}',
    '{"Model_Week": true}',
    '{}',
    '[true]',
    'true',
    '{"model_week": true',
    '',
    '\x00\xff',
))
def G_a_file_not_saying_true_under_the_name_W_is_on_T_off(text):
    _write(text)
    assert not options.is_on(options.MODEL_WEEK)


def G_a_directory_where_the_file_goes_W_is_on_T_off():
    os.makedirs(options.path())
    assert not options.is_on(options.MODEL_WEEK)


def G_another_option_in_the_file_W_turn_T_it_is_left_as_it_was():
    _write(json.dumps({OTHER: "kept", "model_week": False}))
    options.turn(options.MODEL_WEEK, True)
    assert _written() == {OTHER: "kept", "model_week": True}


def G_a_file_that_is_not_json_W_turn_T_written_anew():
    _write("{not json")
    options.turn(options.MODEL_WEEK, True)
    assert _written() == {"model_week": True}


def G_an_option_turned_on_W_the_file_is_looked_at_T_its_owner_alone_reads_it():
    options.turn(options.MODEL_WEEK, True)
    assert stat.S_IMODE(os.stat(options.path()).st_mode) == 0o600


def G_an_option_turned_on_W_the_folder_is_listed_T_no_scratch_file_is_left():
    options.turn(options.MODEL_WEEK, True)
    assert os.listdir(config.home_path()) == ["options.json"]
