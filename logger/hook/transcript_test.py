"""Tests for transcript: what the main thread runs as, off its own transcript.

Naming: G_<premise>_W_<action>_T_<assert>, as in logger_test.py.

Every test writes a real .jsonl under pytest's tmp_path and asks what the last
turn was written as, because the whole module exists to survive a file it does
not own: one Claude Code writes, in a format nothing documents. So the
interesting cases are the malformed ones — a half written line, a record that
is not a dict, a file that is not there — and every one of them has to answer
None rather than raise, since a hook may not disrupt a session.

The record shape is the one a real session writes, checked by dumping a live
transcript rather than taken from documentation: the model sits inside the
message, the effort beside it.
"""

import json

import transcript

MODEL = "claude-opus-5"
OTHER_MODEL = "claude-haiku-4-5-20251001"
EFFORT = "xhigh"


def turn(model, sidechain=False, type_="assistant", effort=None):
    """One assistant record, as Claude Code writes it into a transcript."""
    record = {
        "type": type_,
        "isSidechain": sidechain,
        "uuid": "1f1e2d3c-0000-0000-0000-000000000000",
        "message": {"role": "assistant", "model": model, "content": []},
    }
    if effort is not None:
        record["effort"] = effort
    return record


def write(tmp_path, *records, name="session.jsonl"):
    """A transcript holding these records, and the path to it."""
    path = tmp_path / name
    path.write_text("".join(json.dumps(record) + "\n" for record in records))
    return str(path)


def G_a_transcript_holds_one_assistant_turn_W_the_model_is_resolved_T_it_is_that_turns_model(tmp_path):
    # given
    path = write(tmp_path, turn(MODEL))

    # when
    model = transcript.resolve(path).model

    # then
    assert model == MODEL


def G_the_last_turn_names_an_effort_W_it_is_resolved_T_that_effort_comes_back_with_the_model(tmp_path):
    # given
    path = write(tmp_path, turn(MODEL, effort=EFFORT))

    # when
    resolved = transcript.resolve(path)

    # then
    assert (resolved.model, resolved.effort) == (MODEL, EFFORT)


def G_a_turn_names_no_effort_W_it_is_resolved_T_only_the_model_comes_back(tmp_path):
    # given a model that takes no effort parameter
    path = write(tmp_path, turn(MODEL))

    # when
    resolved = transcript.resolve(path)

    # then
    assert (resolved.model, resolved.effort) == (MODEL, None)


def G_the_effort_changed_mid_session_W_it_is_resolved_T_it_is_the_latest_turns(tmp_path):
    # given
    path = write(tmp_path, turn(MODEL, effort="low"),
                 turn(MODEL, effort=EFFORT))

    # when
    resolved = transcript.resolve(path)

    # then
    assert resolved.effort == EFFORT


def G_the_model_changed_mid_session_W_the_model_is_resolved_T_it_is_the_latest_one(tmp_path):
    # given
    path = write(tmp_path, turn(OTHER_MODEL), turn(MODEL))

    # when
    model = transcript.resolve(path).model

    # then
    assert model == MODEL


def G_a_subagent_wrote_the_last_turn_W_the_model_is_resolved_T_the_sidechain_is_skipped(tmp_path):
    # given
    path = write(tmp_path, turn(MODEL), turn(OTHER_MODEL, sidechain=True))

    # when
    model = transcript.resolve(path).model

    # then
    assert model == MODEL


def G_the_last_records_are_user_turns_W_the_model_is_resolved_T_the_assistant_turn_before_them_answers(tmp_path):
    # given
    path = write(tmp_path, turn(MODEL), turn(OTHER_MODEL, type_="user"))

    # when
    model = transcript.resolve(path).model

    # then
    assert model == MODEL


def G_a_transcript_with_no_assistant_turn_W_the_model_is_resolved_T_nothing_is_answered(tmp_path):
    # given
    path = write(tmp_path, turn(MODEL, type_="user"))

    # when
    model = transcript.resolve(path).model

    # then
    assert model is None


def G_the_last_line_is_half_written_W_the_model_is_resolved_T_the_turn_before_it_answers(tmp_path):
    # given a writer caught mid line, which is what a reader of a live file sees
    path = tmp_path / "session.jsonl"
    path.write_text(json.dumps(turn(MODEL)) + "\n" + '{"type":"assi')

    # when
    model = transcript.resolve(str(path)).model

    # then
    assert model == MODEL


def G_a_record_is_not_an_object_W_the_model_is_resolved_T_it_is_passed_over(tmp_path):
    # given
    path = tmp_path / "session.jsonl"
    path.write_text(json.dumps(turn(MODEL)) + "\n[1, 2, 3]\n")

    # when
    model = transcript.resolve(str(path)).model

    # then
    assert model == MODEL


def G_an_assistant_turn_carries_no_message_W_the_model_is_resolved_T_it_is_passed_over(tmp_path):
    # given
    path = write(tmp_path, turn(MODEL), {"type": "assistant"})

    # when
    model = transcript.resolve(str(path)).model

    # then
    assert model == MODEL


def G_a_model_is_not_a_string_W_the_model_is_resolved_T_it_is_not_answered(tmp_path):
    # given
    path = write(tmp_path, {"type": "assistant", "isSidechain": False,
                            "message": {"model": {"id": MODEL}}})

    # when
    model = transcript.resolve(path).model

    # then
    assert model is None


def G_the_transcript_is_far_longer_than_the_tail_W_the_model_is_resolved_T_the_last_turn_still_answers(tmp_path):
    # given a session long past the point where the whole file is read
    padding = [turn(OTHER_MODEL) for _ in range(4000)]
    path = write(tmp_path, *(padding + [turn(MODEL)]))

    # when
    model = transcript.resolve(path).model

    # then
    assert model == MODEL


def G_no_transcript_path_W_the_model_is_resolved_T_nothing_is_answered():
    # given a payload that carried none

    # when
    model = transcript.resolve(None).model

    # then
    assert model is None


def G_the_file_is_not_there_W_the_model_is_resolved_T_nothing_is_answered(tmp_path):
    # given
    path = str(tmp_path / "never-written.jsonl")

    # when
    model = transcript.resolve(path).model

    # then
    assert model is None


def G_the_path_is_a_directory_W_the_model_is_resolved_T_nothing_is_answered(tmp_path):
    # given
    directory = tmp_path / "not-a-file"
    directory.mkdir()

    # when
    model = transcript.resolve(str(directory)).model

    # then
    assert model is None
