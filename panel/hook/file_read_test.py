"""Tests for panel.hook.file_read: resolution, chars measurement, the row."""

import sqlite3

from panel import config
from panel.hook import file_read
from panel.hook import lineage_record
from panel.hook import lineage_repository
from panel.hook.payload import HookPayload
from panel.repository import file_read_repository


def _read_payload(file_path, session_id="s1", agent_id=None, response=None):
    return {"hook_event_name": "PostToolUse", "session_id": session_id,
            "agent_id": agent_id, "tool_name": "Read",
            "tool_input": {"file_path": file_path},
            "tool_response": response}


def G_command_reading_W_is_read_like_bash_T_true():
    assert file_read.is_read_like_bash({"command": "cat notes.md"})
    assert not file_read.is_read_like_bash({"command": "rm -rf build"})


def G_read_call_W_resolve_read_T_named_path_found_on_disk(tmp_path):
    path = tmp_path / "note.md"
    path.write_text("body")
    named, on_disk, window = file_read.resolve_read(_read_payload(str(path)))
    assert (named, on_disk, window) == (str(path), str(path), None)


def G_grep_over_directory_W_resolve_read_T_named_but_no_file(tmp_path):
    named, on_disk, window = file_read.resolve_read(
        {"tool_name": "Grep", "tool_input": {"path": str(tmp_path)}})
    assert named == str(tmp_path)
    assert on_disk is None
    assert window == "matching lines only"


def G_offset_and_limit_W_resolve_read_T_lines_range(tmp_path):
    path = tmp_path / "note.md"
    path.write_text("body")
    payload = _read_payload(str(path))
    payload["tool_input"].update({"offset": 5, "limit": 10})
    assert file_read.resolve_read(payload)[2] == "lines 5-14"


def G_bash_candidates_W_resolve_read_T_first_real_file_wins(tmp_path):
    real = tmp_path / "real.txt"
    real.write_text("content")
    named, on_disk, window = file_read.resolve_read(
        {"tool_name": "Bash",
         "tool_input": {"command": "head -3 missing.txt {}".format(real)}})
    assert named == str(real)
    assert on_disk == str(real)
    assert window == "first 3 lines"


def _read_response(content, start_line=1, total_lines=None):
    """A Read tool response, shaped as Claude Code hands one back."""
    lines = content.count("\n") + 1
    return {"type": "text",
            "file": {"filePath": "/tmp/x", "content": content,
                     "startLine": start_line, "numLines": lines,
                     "totalLines": total_lines or lines}}


def G_utf8_file_W_measure_T_characters_not_bytes(tmp_path):
    path = tmp_path / "note.md"
    path.write_text("héllo", encoding="utf-8")
    event = HookPayload(_read_payload(str(path)))
    assert file_read.measure(event, str(path)) == (5, None)


def G_a_read_of_part_of_a_file_W_measure_T_the_part_not_the_file(tmp_path):
    path = tmp_path / "long.md"
    path.write_text("\n".join("line {}".format(number)
                              for number in range(1, 101)))
    event = HookPayload(_read_payload(
        str(path), response=_read_response("line 1\nline 2", 1, 100)))
    chars, estimate_of = file_read.measure(event, str(path))
    assert estimate_of is None
    assert chars == len("1\tline 1\n2\tline 2")
    assert chars < len(path.read_text())


def G_a_truncated_read_W_resolve_read_T_the_window_comes_off_the_response(
        tmp_path):
    path = tmp_path / "long.md"
    path.write_text("body")
    payload = _read_payload(
        str(path), response=_read_response("a\nb\nc", 1, 2128))
    assert file_read.resolve_read(payload)[2] == "lines 1-3"


def G_a_whole_file_response_W_resolve_read_T_no_window_despite_the_limit(
        tmp_path):
    path = tmp_path / "short.md"
    path.write_text("body")
    payload = _read_payload(
        str(path), response=_read_response("a\nb\nc", 1, 3))
    payload["tool_input"].update({"offset": 1, "limit": 2000})
    assert file_read.resolve_read(payload)[2] is None


def G_a_command_that_printed_W_measure_T_what_it_printed(tmp_path):
    path = tmp_path / "note.md"
    path.write_text("hello")
    event = HookPayload(_read_payload(str(path), response="out"))
    assert file_read.measure(event, str(path)) == (
        3, file_read_repository.OUTPUT_ESTIMATE)


def G_a_binary_file_and_no_response_W_measure_T_unmeasured(tmp_path):
    path = tmp_path / "blob.bin"
    path.write_bytes(b"\xff\xfe\x00\xff")
    event = HookPayload(_read_payload(str(path)))
    assert file_read.measure(event, str(path)) == (None, None)


def G_a_file_past_the_cap_and_no_response_W_measure_T_unmeasured(
        tmp_path, monkeypatch):
    path = tmp_path / "big.txt"
    path.write_text("hello")
    monkeypatch.setattr(file_read, "_MEASURABLE_BYTES_LIMIT", 4)
    event = HookPayload(_read_payload(str(path)))
    assert file_read.measure(event, str(path)) == (None, None)


def G_no_file_empty_output_W_measure_T_real_zero():
    event = HookPayload(_read_payload("missing.txt", response=""))
    assert file_read.measure(event, None) == (
        0, file_read_repository.OUTPUT_ESTIMATE)


def G_no_response_W_measure_T_the_file_is_the_fallback(tmp_path):
    path = tmp_path / "note.md"
    path.write_text("hello")
    event = HookPayload(_read_payload(str(path)))
    assert file_read.measure(event, str(path)) == (5, None)


def G_no_file_no_response_W_measure_T_unmeasured():
    event = HookPayload(_read_payload("missing.txt"))
    assert file_read.measure(event, None) == (None, None)


def G_subagent_read_W_record_T_row_with_reresolved_parent(
        tmp_path, monkeypatch):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path / "db"))
    monkeypatch.setenv(config.LINEAGE_ROOT_ENV, str(tmp_path / "lineage"))
    lineage_repository.record_edge(
        config.lineage_root_path(), "s1", agent_id="c1", parent="p1",
        tool_use_id="t1", source=lineage_record.SOURCE_TOOL_RESULT)
    note = tmp_path / "note.md"
    note.write_text("12345")
    assert file_read.record(_read_payload(str(note), agent_id="c1")) is True
    row = sqlite3.connect(config.db_path()).execute(
        "SELECT at, agent_id, parent_agent_id, file_path, chars, estimate_of "
        "FROM file_reads").fetchone()
    assert row[0].endswith("+00:00")
    assert row[1:] == ("c1", "p1", str(note), 5, None)


def G_garbage_payload_W_record_T_false_and_no_raise(tmp_path, monkeypatch):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path / "db"))
    monkeypatch.setenv(config.LINEAGE_ROOT_ENV, str(tmp_path / "lineage"))
    assert file_read.record(None) is False
    assert file_read.record({"tool_name": "Read"}) is False
