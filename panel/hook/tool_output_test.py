"""Tests for panel.hook.tool_output: a response counted as what was shown.

The fixtures are the response shapes Claude Code really hands back, and the
figure each is checked against is the length of the text the model really
received for it, taken from recorded transcripts.
"""

import json

from panel.hook import tool_output

READ_SLICE = "using UnityEngine;\n\npublic static class WaveMath\n{\n}"
NUMBERED = "1\tusing UnityEngine;\n2\t\n3\tpublic static class WaveMath\n4\t{\n5\t}"


def read_response(content, start_line=1):
    return {"type": "text",
            "file": {"filePath": "/tmp/WaveMath.cs", "content": content,
                     "startLine": start_line, "numLines": 5, "totalLines": 5}}


def bash_response(stdout, stderr="", **extra):
    return dict({"stdout": stdout, "stderr": stderr, "interrupted": False,
                 "isImage": False, "noOutputExpected": False}, **extra)


def G_no_response_W_chars_T_none():
    assert tool_output.chars(None) is None


def G_string_response_W_chars_T_its_own_length():
    assert tool_output.chars("already text") == len("already text")


def G_a_read_response_W_chars_T_the_slice_behind_its_line_numbers():
    assert tool_output.chars(read_response(READ_SLICE)) == len(NUMBERED)


def G_a_windowed_read_W_chars_T_the_numbers_are_the_files_own():
    wide = tool_output.chars(read_response(READ_SLICE, start_line=100))
    assert wide == len(READ_SLICE) + 5 * len("100\t")


def G_a_read_response_W_chars_T_it_is_not_the_json_it_arrived_as():
    response = read_response(READ_SLICE)
    assert tool_output.chars(response) < len(json.dumps(response))


def G_a_bash_response_W_chars_T_both_streams_and_no_metadata():
    response = bash_response("out", "err")
    assert tool_output.chars(response) == len("outerr")


def G_a_bash_response_of_nothing_W_chars_T_a_real_zero():
    assert tool_output.chars(bash_response("")) == 0


def G_an_output_too_large_to_show_W_chars_T_the_preview_that_stood_in():
    path = "/home/kim/.claude/projects/x/tool-results/bcg653otq.txt"
    response = bash_response("x" * 30000, persistedOutputPath=path,
                             persistedOutputSize=122014)
    counted = tool_output.chars(response)
    assert counted < 3000
    assert counted > 2000


def G_an_unknown_dict_response_W_chars_T_its_json_length():
    assert tool_output.chars({"a": 1}) == len('{"a": 1}')


def G_a_list_response_W_chars_T_its_json_length():
    assert tool_output.chars([1, "two"]) == len('[1, "two"]')


def G_an_unserialisable_response_W_chars_T_its_repr_length():
    marker = object()
    assert tool_output.chars(marker) == len(str(marker))


def G_a_read_response_W_is_file_content_T_true():
    assert tool_output.is_file_content(read_response(READ_SLICE))


def G_an_image_read_W_chars_T_unmeasured_rather_than_its_encoding():
    response = {"type": "image",
                "file": {"filePath": "/tmp/shot.png", "base64": "A" * 120000,
                         "type": "image/png", "originalSize": 90204}}
    assert tool_output.chars(response) is None


def G_a_bash_response_W_is_file_content_T_false():
    assert not tool_output.is_file_content(bash_response("out"))
