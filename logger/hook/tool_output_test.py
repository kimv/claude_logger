"""Tests for tool_output: what a finished call handed back, as one string.

Naming: G_<premise>_W_<action>_T_<assert>.

Two callers measure this field and neither may raise inside a hook, so the
shapes pinned here are the ones a tool can actually answer with — a string, a
structure, nothing at all, and something that will not serialise.
"""

import tool_output


class Unserialisable:
    """A response json.dumps refuses, which some MCP tool will one day return."""

    def __repr__(self):
        return "<unserialisable>"


def G_a_string_response_W_it_is_flattened_T_it_comes_back_unchanged():
    # when
    answer = tool_output.text("two hundred lines of pytest output")

    # then
    assert answer == "two hundred lines of pytest output"


def G_a_structured_response_W_it_is_flattened_T_it_comes_back_as_the_json_it_arrived_as():
    # when
    answer = tool_output.text({"numFiles": 2})

    # then
    assert answer == '{"numFiles": 2}'


def G_a_payload_carrying_no_response_W_it_is_flattened_T_it_is_none():
    # given - what separates a finished call from one that has not run
    # when
    answer = tool_output.text(None)

    # then
    assert answer is None


def G_a_response_json_refuses_W_it_is_flattened_T_its_repr_stands_in_and_nothing_raises():
    # when
    answer = tool_output.text(Unserialisable())

    # then
    assert answer == "<unserialisable>"


def G_an_empty_response_W_it_is_flattened_T_it_is_an_empty_string_and_never_none():
    # given - a call that printed nothing is not a call that did not run
    # when
    answer = tool_output.text("")

    # then
    assert answer == ""
