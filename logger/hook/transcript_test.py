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
message, the effort beside it, and the usage block inside the message too.

The context tests at the end are about a second file as much as a second field.
A subagent's turns are not in the transcript the payload names — they are in
one derived from it — and every record in that file carries the sidechain flag
that the session's own reader exists to skip. That inversion is the trap, so it
is tested from both sides.
"""

import json

import transcript

MODEL = "claude-opus-5"
OTHER_MODEL = "claude-haiku-4-5-20251001"
EFFORT = "xhigh"


def turn(model, sidechain=False, type_="assistant", effort=None, usage=None):
    """One assistant record, as Claude Code writes it into a transcript."""
    record = {
        "type": type_,
        "isSidechain": sidechain,
        "uuid": "1f1e2d3c-0000-0000-0000-000000000000",
        "message": {"role": "assistant", "model": model, "content": []},
    }
    if effort is not None:
        record["effort"] = effort
    if usage is not None:
        record["message"]["usage"] = usage
    return record


def usage(fresh=0, creating=0, cached=0, output=1405):
    """A usage block with the four figures a real one carries.

    `output` is there to be ignored: it is what came back rather than what was
    sent, so no test that adds it up should ever reach the total below.
    """
    return {"input_tokens": fresh,
            "cache_creation_input_tokens": creating,
            "cache_read_input_tokens": cached,
            "output_tokens": output}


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


# --- How full the context is -----------------------------------------------

def G_a_turn_names_all_three_input_figures_W_the_context_is_resolved_T_they_are_summed(tmp_path):
    # given the shape a live transcript carries, output_tokens included
    path = write(tmp_path, turn(MODEL, usage=usage(fresh=2, creating=195,
                                                   cached=383215)))

    # when
    context = transcript.resolve_context(path)

    # then output_tokens is not in it: it came back, it was not sent
    assert context == 383412


def G_two_turns_carry_a_usage_W_the_context_is_resolved_T_the_newest_answers(tmp_path):
    # given a window that grew, then was compacted
    path = write(tmp_path,
                 turn(MODEL, usage=usage(cached=180000)),
                 turn(MODEL, usage=usage(cached=24000)))

    # when
    context = transcript.resolve_context(path)

    # then the figure falls with the window rather than being a running total
    assert context == 24000


def G_the_last_turn_carries_no_usage_W_the_context_is_resolved_T_the_one_before_answers(tmp_path):
    # given
    path = write(tmp_path,
                 turn(MODEL, usage=usage(cached=51000)),
                 turn(MODEL))

    # when
    context = transcript.resolve_context(path)

    # then a record this cannot read is passed over, not counted as nothing
    assert context == 51000


def G_a_usage_names_none_of_the_three_W_the_context_is_resolved_T_nothing_is_answered(tmp_path):
    # given a block whose shape this does not understand
    path = write(tmp_path, turn(MODEL, usage={"output_tokens": 12}))

    # when
    context = transcript.resolve_context(path)

    # then None rather than a zero: a prompt of no tokens was never sent
    assert context is None


def G_the_newest_turn_is_a_subagents_W_the_context_is_resolved_T_the_main_threads_answers(tmp_path):
    # given a subagent's turn written into the session's own transcript
    path = write(tmp_path,
                 turn(MODEL, usage=usage(cached=90000)),
                 turn(OTHER_MODEL, sidechain=True, usage=usage(cached=7000)))

    # when
    context = transcript.resolve_context(path)

    # then a sidechain record answers for another agent's window
    assert context == 90000


def G_no_transcript_holds_a_usage_W_the_context_is_resolved_T_nothing_is_answered(tmp_path):
    # given
    path = write(tmp_path, turn(MODEL))

    # when / then every way of failing to answer is a None
    assert transcript.resolve_context(path) is None
    assert transcript.resolve_context(None) is None
    assert transcript.resolve_context(str(tmp_path / "gone.jsonl")) is None


# --- A subagent's own transcript -------------------------------------------

AGENT_ID = "a2ea5ee8d1f4da89a"


def subagent(tmp_path, agent_id, *records, session="session.jsonl", run=None):
    """A subagent transcript where Claude Code puts one, and the session path.

    The layout is the measured one: the session transcript with its extension
    dropped becomes a directory, and the agent's own file sits under
    `subagents/` inside it, named after the same id the payload carries. Naming
    a `run` puts it where the `Workflow` tool writes instead, a run directory
    deeper under `subagents/workflows/`.
    """
    session_path = tmp_path / session
    session_path.write_text("")
    directory = tmp_path / session_path.stem / "subagents"
    if run:
        directory = directory / "workflows" / run
    directory.mkdir(parents=True)
    agent_path = directory / "agent-{}.jsonl".format(agent_id)
    agent_path.write_text(
        "".join(json.dumps(record) + "\n" for record in records))
    return str(session_path)


def G_a_subagent_has_a_transcript_W_its_context_is_resolved_T_its_own_figure_answers(tmp_path):
    # given every record flagged as a sidechain, which is how they are written
    session_path = subagent(
        tmp_path, AGENT_ID,
        turn(MODEL, sidechain=True, usage=usage(fresh=2, creating=850,
                                                cached=183800)))

    # when
    context = transcript.resolve_subagent_context(session_path, AGENT_ID)

    # then the flag that the session's own reader skips is kept here
    assert context == 184652


def G_a_subagent_has_no_transcript_W_its_context_is_resolved_T_nothing_is_answered(tmp_path):
    # given a session whose subagents directory names another agent entirely
    session_path = subagent(tmp_path, AGENT_ID,
                            turn(MODEL, sidechain=True, usage=usage()))

    # when an agent Claude Code started internally is asked about
    context = transcript.resolve_subagent_context(session_path, "anever")

    # then
    assert context is None


def G_a_subagent_is_asked_about_W_the_path_is_derived_T_it_is_under_the_session(tmp_path):
    # given
    session_path = subagent(tmp_path, AGENT_ID,
                            turn(MODEL, sidechain=True, usage=usage()))

    # when
    path = transcript.subagent_transcript_path(session_path, AGENT_ID)

    # then
    assert path.endswith("/session/subagents/agent-{}.jsonl".format(AGENT_ID))


def G_a_workflow_agent_has_a_transcript_W_its_context_is_resolved_T_its_own_figure_answers(tmp_path):
    # given the layout the Workflow tool writes, a run directory deeper
    session_path = subagent(
        tmp_path, AGENT_ID,
        turn(MODEL, sidechain=True, usage=usage(fresh=2, creating=2923,
                                                cached=189734)),
        run="wf_2a4bc31f-cee")

    # when
    context = transcript.resolve_subagent_context(session_path, AGENT_ID)

    # then a workflow's agent reads its own window like any other subagent's
    assert context == 192659


def G_a_workflow_agent_is_asked_about_W_the_path_is_derived_T_the_run_is_searched_for(tmp_path):
    # given a run id nothing on the payload names
    session_path = subagent(tmp_path, AGENT_ID,
                            turn(MODEL, sidechain=True, usage=usage()),
                            run="wf_2a4bc31f-cee")

    # when
    path = transcript.subagent_transcript_path(session_path, AGENT_ID)

    # then
    assert path.endswith(
        "/session/subagents/workflows/wf_2a4bc31f-cee/"
        "agent-{}.jsonl".format(AGENT_ID))


def G_a_workflow_run_holds_another_agent_W_this_one_is_asked_about_T_nothing_is_answered(tmp_path):
    # given
    session_path = subagent(tmp_path, AGENT_ID,
                            turn(MODEL, sidechain=True, usage=usage()),
                            run="wf_2a4bc31f-cee")

    # when an agent no run directory names is asked about
    context = transcript.resolve_subagent_context(session_path, "anever")

    # then the search answers None rather than some other agent's window
    assert transcript.subagent_transcript_path(session_path, "anever") is None
    assert context is None


def G_neither_a_path_nor_an_id_W_a_subagent_context_is_resolved_T_nothing_is_answered():
    # when / then a payload missing either field answers None rather than raising
    assert transcript.resolve_subagent_context(None, AGENT_ID) is None
    assert transcript.resolve_subagent_context("/tmp/session.jsonl", "") is None
    assert transcript.subagent_transcript_path(None, AGENT_ID) is None
