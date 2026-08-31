"""Tests for panel.hook.lineage_record: record shapes and total reads."""

from datetime import datetime

from panel.hook import lineage_record


def G_full_spawn_W_read_as_spawn_T_fields_round_trip():
    record = lineage_record.spawn(
        tool_use_id="t1", spawner="a1", agent_type="general",
        model="opus", name="child")
    assert lineage_record.as_spawn(record) == lineage_record.Spawn(
        tool_use_id="t1", spawner="a1", agent_type="general",
        model="opus", name="child")


def G_spawn_without_optionals_W_build_T_optional_keys_left_out():
    record = lineage_record.spawn(tool_use_id="t1", spawner=None)
    assert "agent_type" not in record
    assert "model" not in record
    assert "name" not in record


def G_spawn_with_empty_tool_use_id_W_read_as_spawn_T_none():
    record = lineage_record.spawn(tool_use_id="", spawner="a1")
    assert lineage_record.as_spawn(record) is None


def G_tool_result_edge_W_read_as_edge_T_fields_round_trip():
    record = lineage_record.edge(
        agent_id="c1", parent="a1", tool_use_id="t1",
        source=lineage_record.SOURCE_TOOL_RESULT, model="claude-x")
    assert lineage_record.as_edge(record) == lineage_record.Edge(
        agent_id="c1", parent="a1", tool_use_id="t1", model="claude-x",
        source=lineage_record.SOURCE_TOOL_RESULT, paired=True)


def G_any_edge_W_inspect_keys_T_no_guess_key():
    record = lineage_record.edge(
        agent_id="c1", parent=None, tool_use_id="t1",
        source=lineage_record.SOURCE_CLAIM)
    assert "guess" not in record


def G_paired_edge_W_build_T_paired_key_left_out_and_reads_true():
    record = lineage_record.edge(
        agent_id="c1", parent=None, tool_use_id="t1",
        source=lineage_record.SOURCE_CLAIM)
    assert "paired" not in record
    assert lineage_record.as_edge(record).paired is True


def G_unpaired_edge_W_build_T_paired_false_written_and_read():
    record = lineage_record.edge(
        agent_id="c1", parent=None, tool_use_id="t1",
        source=lineage_record.SOURCE_CLAIM, paired=False)
    assert record["paired"] is False
    assert lineage_record.as_edge(record).paired is False


def G_detail_with_no_effort_W_build_T_no_effort_marker_stored():
    record = lineage_record.detail(agent_id="c1", effort=None)
    assert lineage_record.as_detail(record) == lineage_record.Detail(
        agent_id="c1", effort=lineage_record.NO_EFFORT)


def G_detail_missing_agent_id_W_read_as_detail_T_none():
    record = lineage_record.detail(agent_id="", effort="high")
    assert lineage_record.as_detail(record) is None


def G_each_record_kind_W_build_T_at_is_aware_iso():
    records = (
        lineage_record.spawn(tool_use_id="t1", spawner=None),
        lineage_record.edge(agent_id="c1", parent=None, tool_use_id="t1",
                            source=lineage_record.SOURCE_CLAIM),
        lineage_record.detail(agent_id="c1", effort="high"))
    for record in records:
        assert datetime.fromisoformat(record["at"]).tzinfo is not None


def G_record_of_another_kind_W_read_as_each_shape_T_none():
    spawn = lineage_record.spawn(tool_use_id="t1", spawner=None)
    detail = lineage_record.detail(agent_id="c1", effort="high")
    assert lineage_record.as_edge(spawn) is None
    assert lineage_record.as_detail(spawn) is None
    assert lineage_record.as_spawn(detail) is None


def G_droppable_keys_W_inspect_order_T_name_model_agent_type():
    assert lineage_record.DROPPABLE_KEYS == ("name", "model", "agent_type")
