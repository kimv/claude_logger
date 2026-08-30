"""Tests for the append-only lineage records the hook keeps.

Naming: G_<premise>_W_<action>_T_<assert>, as in logger_test.py.

Everything here writes real files under pytest's tmp_path and asserts on what
is read back, because what is being tested is exactly the file behaviour: that
a record survives a concurrent append whole, that a half-written tail costs one
record and not the map, and that an unwritable root is reported rather than
raised. Mocking the filesystem would test none of it.

Expected values are spelled out literally rather than imported from the module
under test, so that a changed constant fails a test instead of being followed.

The precedence between an agent's records now lives in lineage_fold.py, and it
is still asked for here rather than in a file of its own: every one of these
tests writes records and reads them back through `read`, which is the door the
hook uses, and testing the fold against records built in memory would drop the
round trip these prove.
"""

import json
import os
import time
from multiprocessing import get_context

import lineage_record
import lineage_store

SESSION_ID = "session-7"
OTHER_SESSION_ID = "session-8"
AGENT_A = "a1111111111111111"
AGENT_B = "b2222222222222222"
AGENT_C = "c3333333333333333"
TOOL_USE_ONE = "toolu_01aaaaaaaaaaaaaaaaaaaaaa"
TOOL_USE_TWO = "toolu_01bbbbbbbbbbbbbbbbbbbbbb"
GENERAL_PURPOSE = "general-purpose"
EFFORT = "xhigh"
RESOLVED_MODEL = "claude-sonnet-5"
MAX_RECORD_BYTES = 1024

# One append per process, which is what a real pair of concurrent hooks does,
# times enough of them that an interleaved write would show up.
APPENDING_PROCESSES = 8
APPENDS_EACH = 25


def session_file(root, session_id=SESSION_ID):
    return os.path.join(str(root), session_id + ".jsonl")


def raw_lines(root, session_id=SESSION_ID):
    with open(session_file(root, session_id)) as lineage_file:
        return lineage_file.read().splitlines()


def append_many(arguments):
    """One process's share of a concurrent append. Top level, so it pickles."""
    root, first_agent = arguments
    for index in range(APPENDS_EACH):
        lineage_store.record_edge(
            root, SESSION_ID,
            agent_id="{}-{}".format(first_agent, index),
            parent=AGENT_A, tool_use_id=TOOL_USE_ONE,
            source=lineage_record.SOURCE_CLAIM)
    return True


def G_a_spawn_was_recorded_W_the_records_are_read_T_the_spawn_is_returned(tmp_path):
    # given
    lineage_store.record_spawn(str(tmp_path), SESSION_ID, TOOL_USE_ONE,
                               spawner=AGENT_A, agent_type=GENERAL_PURPOSE,
                               model="sonnet")

    # when
    spawns = lineage_store.read(
        str(tmp_path), SESSION_ID).unclaimed_spawns(GENERAL_PURPOSE)

    # then
    assert spawns == [lineage_record.Spawn(
        tool_use_id=TOOL_USE_ONE, spawner=AGENT_A,
        agent_type=GENERAL_PURPOSE, model="sonnet", name=None)]


def G_an_edge_was_recorded_W_the_records_are_folded_T_the_child_maps_to_its_parent(tmp_path):
    # given
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                              parent=AGENT_A, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_CLAIM)

    # when
    edges = lineage_store.read(str(tmp_path), SESSION_ID).edges

    # then
    assert edges == {AGENT_B: AGENT_A}


def G_the_main_thread_spawned_it_W_the_records_are_folded_T_the_parent_is_null(tmp_path):
    # given
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_A,
                              parent=None, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_CLAIM)

    # when
    edges = lineage_store.read(str(tmp_path), SESSION_ID).edges

    # then
    assert edges == {AGENT_A: None}


def G_an_edge_was_recorded_W_a_spawn_is_looked_for_T_that_spawn_counts_as_claimed(tmp_path):
    # given
    lineage_store.record_spawn(str(tmp_path), SESSION_ID, TOOL_USE_ONE,
                               spawner=AGENT_A, agent_type=GENERAL_PURPOSE)
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                              parent=AGENT_A, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_CLAIM)

    # when
    unclaimed = lineage_store.read(
        str(tmp_path), SESSION_ID).unclaimed_spawns(GENERAL_PURPOSE)

    # then
    assert unclaimed == []


def G_two_edges_name_one_agent_W_the_records_are_folded_T_the_later_one_wins(tmp_path):
    # given
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_C,
                              parent=AGENT_A, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_CLAIM)
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_C,
                              parent=AGENT_B, tool_use_id=TOOL_USE_TWO,
                              source=lineage_record.SOURCE_CLAIM)

    # when
    edges = lineage_store.read(str(tmp_path), SESSION_ID).edges

    # then
    assert edges == {AGENT_C: AGENT_B}


def G_a_claim_was_written_after_a_tool_result_W_the_records_are_folded_T_the_tool_result_still_wins(tmp_path):
    # given
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_C,
                              parent=AGENT_A, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_TOOL_RESULT)
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_C,
                              parent=AGENT_B, tool_use_id=TOOL_USE_TWO,
                              source=lineage_record.SOURCE_CLAIM)

    # when
    edges = lineage_store.read(str(tmp_path), SESSION_ID).edges

    # then
    assert edges == {AGENT_C: AGENT_A}


def G_a_claim_took_a_spawn_the_tool_result_gave_elsewhere_W_the_records_are_folded_T_that_claim_is_dropped(tmp_path):
    # given
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                              parent=None, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_CLAIM, guess=True)
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_C,
                              parent=AGENT_A, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_TOOL_RESULT)

    # when
    lineage = lineage_store.read(str(tmp_path), SESSION_ID)

    # then
    assert lineage.edges == {AGENT_C: AGENT_A}
    assert lineage.contradicted(AGENT_B) is True


def G_a_claim_was_never_contradicted_W_the_records_are_checked_T_it_is_not_reported_as_one(tmp_path):
    # given
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                              parent=None, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_CLAIM)

    # when
    contradicted = lineage_store.read(
        str(tmp_path), SESSION_ID).contradicted(AGENT_B)

    # then
    assert contradicted is False


def G_a_claimed_spawn_named_a_model_W_the_details_are_folded_T_the_child_carries_it(tmp_path):
    # given
    lineage_store.record_spawn(str(tmp_path), SESSION_ID, TOOL_USE_ONE,
                               spawner=None, agent_type=GENERAL_PURPOSE,
                               model="sonnet")
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                              parent=None, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_CLAIM)
    lineage_store.record_detail(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                                effort=EFFORT)

    # when
    details = lineage_store.read(
        str(tmp_path), SESSION_ID).details_of(AGENT_B)

    # then
    assert details == lineage_record.Details(
        model="sonnet", effort=EFFORT, name=None)


def G_the_tool_result_resolved_a_model_W_the_details_are_folded_T_it_beats_the_one_asked_for(tmp_path):
    # given
    lineage_store.record_spawn(str(tmp_path), SESSION_ID, TOOL_USE_ONE,
                               spawner=None, agent_type=GENERAL_PURPOSE,
                               model="sonnet")
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                              parent=None, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_CLAIM)
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                              parent=None, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_TOOL_RESULT,
                              model=RESOLVED_MODEL)
    lineage_store.record_detail(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                                effort=EFFORT)

    # when
    details = lineage_store.read(
        str(tmp_path), SESSION_ID).details_of(AGENT_B)

    # then
    assert details == lineage_record.Details(
        model=RESOLVED_MODEL, effort=EFFORT, name=None)


def G_the_call_named_no_model_W_the_details_are_folded_T_the_model_is_none_and_the_effort_stands(tmp_path):
    # given
    lineage_store.record_spawn(str(tmp_path), SESSION_ID, TOOL_USE_ONE,
                               spawner=None, agent_type=GENERAL_PURPOSE)
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                              parent=None, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_CLAIM)
    lineage_store.record_detail(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                                effort=EFFORT)

    # when
    details = lineage_store.read(
        str(tmp_path), SESSION_ID).details_of(AGENT_B)

    # then
    assert details == lineage_record.Details(
        model=None, effort=EFFORT, name=None)


def G_the_agents_model_takes_no_effort_W_a_detail_is_recorded_T_that_is_kept_apart_from_unobserved(tmp_path):
    # given
    lineage_store.record_detail(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                                effort=None)

    # when
    details = lineage_store.read(
        str(tmp_path), SESSION_ID).details_of(AGENT_B)

    # then
    assert details == lineage_record.Details(
        model=None, effort=lineage_record.NO_EFFORT, name=None)
    assert lineage_record.NO_EFFORT is not None


def G_nothing_saw_an_agents_spawn_W_its_effort_is_recorded_T_it_still_folds(tmp_path):
    # given
    lineage_store.record_detail(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                                effort=EFFORT)

    # when
    details = lineage_store.read(
        str(tmp_path), SESSION_ID).details_of(AGENT_B)

    # then
    assert details == lineage_record.Details(
        model=None, effort=EFFORT, name=None)


def G_an_edge_has_no_spawn_behind_it_W_the_details_are_folded_T_both_fields_are_none(tmp_path):
    # given
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                              parent=AGENT_A, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_CLAIM)

    # when
    details = lineage_store.read(
        str(tmp_path), SESSION_ID).details_of(AGENT_B)

    # then
    assert details == lineage_record.Details(
        model=None, effort=None, name=None)


def G_a_claim_took_a_spawn_the_tool_result_gave_elsewhere_W_the_details_are_folded_T_that_claim_is_dropped(tmp_path):
    # given
    lineage_store.record_spawn(str(tmp_path), SESSION_ID, TOOL_USE_ONE,
                               spawner=AGENT_A, agent_type=GENERAL_PURPOSE,
                               model="sonnet")
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                              parent=None, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_CLAIM, guess=True)
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_C,
                              parent=AGENT_A, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_TOOL_RESULT,
                              model=RESOLVED_MODEL)
    lineage_store.record_detail(str(tmp_path), SESSION_ID, agent_id=AGENT_C,
                                effort=EFFORT)

    # when
    lineage = lineage_store.read(str(tmp_path), SESSION_ID)

    # then
    assert lineage.details_of(AGENT_C) == lineage_record.Details(
        model=RESOLVED_MODEL, effort=EFFORT, name=None)
    assert lineage.details_of(AGENT_B) is lineage_record.NOTHING_KNOWN


def G_the_last_line_is_half_written_W_the_records_are_read_T_the_whole_ones_are_still_returned(tmp_path):
    # given
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                              parent=AGENT_A, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_CLAIM)
    with open(session_file(tmp_path), "a") as lineage_file:
        lineage_file.write('{"k":"edge","agent_id":"c333')

    # when
    edges = lineage_store.read(str(tmp_path), SESSION_ID).edges

    # then
    assert edges == {AGENT_B: AGENT_A}


def G_the_file_holds_nothing_that_parses_W_the_records_are_read_T_there_are_none(tmp_path):
    # given
    (tmp_path / (SESSION_ID + ".jsonl")).write_text("not json at all\n\x00\n")

    # when
    records = lineage_store.read(str(tmp_path), SESSION_ID).records

    # then
    assert records == []


def G_no_lineage_file_was_ever_written_W_the_records_are_read_T_there_are_none(tmp_path):
    # given
    root = str(tmp_path / "never-created")

    # when
    records = lineage_store.read(root, SESSION_ID).records

    # then
    assert records == []


def G_there_is_no_session_id_W_a_spawn_is_recorded_T_it_reports_failure(tmp_path):
    # given
    session_id = None

    # when
    recorded = lineage_store.record_spawn(str(tmp_path), session_id,
                                          TOOL_USE_ONE, spawner=None)

    # then
    assert recorded is False


def G_the_lineage_root_is_a_file_W_a_spawn_is_recorded_T_it_reports_failure_without_raising(tmp_path):
    # given
    root = tmp_path / "root-is-a-file"
    root.write_text("")

    # when
    recorded = lineage_store.record_spawn(str(root), SESSION_ID, TOOL_USE_ONE,
                                          spawner=None)

    # then
    assert recorded is False


def G_the_model_is_far_over_the_record_cap_W_a_spawn_is_recorded_T_it_is_dropped_and_the_type_kept(tmp_path):
    # given
    huge_model = "m" * 4000

    # when
    lineage_store.record_spawn(str(tmp_path), SESSION_ID, TOOL_USE_ONE,
                               spawner=AGENT_A, agent_type=GENERAL_PURPOSE,
                               model=huge_model)

    # then
    written = raw_lines(tmp_path)
    assert len(written[0].encode("utf-8")) + 1 <= MAX_RECORD_BYTES
    assert lineage_store.read(
        str(tmp_path), SESSION_ID).unclaimed_spawns(GENERAL_PURPOSE) == [
        lineage_record.Spawn(tool_use_id=TOOL_USE_ONE, spawner=AGENT_A,
                             agent_type=GENERAL_PURPOSE, model=None,
                             name=None)]


def G_two_processes_append_at_once_W_both_have_returned_T_every_record_is_intact(tmp_path):
    # given
    root = str(tmp_path)
    shares = [(root, "agent-{}".format(index))
              for index in range(APPENDING_PROCESSES)]

    # when
    with get_context("fork").Pool(APPENDING_PROCESSES) as pool:
        pool.map(append_many, shares)

    # then
    written = raw_lines(tmp_path)
    assert len(written) == APPENDING_PROCESSES * APPENDS_EACH
    assert all(json.loads(line)["k"] == "edge" for line in written)


def G_two_sessions_record_at_once_W_each_is_read_T_neither_sees_the_others_records(tmp_path):
    # given
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                              parent=AGENT_A, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_CLAIM)
    lineage_store.record_edge(str(tmp_path), OTHER_SESSION_ID,
                              agent_id=AGENT_C, parent=None,
                              tool_use_id=TOOL_USE_TWO,
                              source=lineage_record.SOURCE_CLAIM)

    # when
    edges = lineage_store.read(str(tmp_path), SESSION_ID).edges
    other_edges = lineage_store.read(
        str(tmp_path), OTHER_SESSION_ID).edges

    # then
    assert edges == {AGENT_B: AGENT_A}
    assert other_edges == {AGENT_C: None}


def G_a_lineage_file_is_three_days_old_W_a_record_is_appended_T_it_is_unlinked(tmp_path):
    # given
    stale = tmp_path / "session-from-monday.jsonl"
    stale.write_text("")
    three_days_ago = time.time() - 3 * 24 * 60 * 60
    os.utime(str(stale), (three_days_ago, three_days_ago))

    # when
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                              parent=AGENT_A, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_CLAIM)

    # then
    assert not stale.exists()


def G_a_lineage_file_is_a_day_old_W_a_record_is_appended_T_it_is_kept(tmp_path):
    # given
    yesterdays = tmp_path / "session-from-yesterday.jsonl"
    yesterdays.write_text("")
    a_day_ago = time.time() - 24 * 60 * 60
    os.utime(str(yesterdays), (a_day_ago, a_day_ago))

    # when
    lineage_store.record_edge(str(tmp_path), SESSION_ID, agent_id=AGENT_B,
                              parent=AGENT_A, tool_use_id=TOOL_USE_ONE,
                              source=lineage_record.SOURCE_CLAIM)

    # then
    assert yesterdays.exists()
