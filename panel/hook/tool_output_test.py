"""Tests for panel.hook.tool_output: any response becomes one string."""

from panel.hook import tool_output


def G_no_response_W_text_T_none():
    assert tool_output.text(None) is None


def G_string_response_W_text_T_same_string():
    assert tool_output.text("already text") == "already text"


def G_dict_response_W_text_T_json_string():
    assert tool_output.text({"a": 1}) == '{"a": 1}'


def G_list_response_W_text_T_json_string():
    assert tool_output.text([1, "two"]) == '[1, "two"]'


def G_unserialisable_response_W_text_T_repr_fallback():
    marker = object()
    assert tool_output.text(marker) == str(marker)
