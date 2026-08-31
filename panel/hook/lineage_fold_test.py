"""Tests for panel.hook.lineage_fold: which records win and what they say."""

from panel.hook import lineage_fold
from panel.hook import lineage_record


def _spawn(tool_use_id, agent_type="general", model=None, name=None):
    return lineage_record.spawn(
        tool_use_id=tool_use_id, spawner=None, agent_type=agent_type,
        model=model, name=name)


def _claim(agent_id, tool_use_id, parent=None, paired=True):
    return lineage_record.edge(
        agent_id=agent_id, parent=parent, tool_use_id=tool_use_id,
        source=lineage_record.SOURCE_CLAIM, paired=paired)


def _tool_result(agent_id, tool_use_id, parent=None, model=None):
    return lineage_record.edge(
        agent_id=agent_id, parent=parent, tool_use_id=tool_use_id,
        source=lineage_record.SOURCE_TOOL_RESULT, model=model)


def G_claim_then_tool_result_W_fold_T_tool_result_parent_wins():
    lineage = lineage_fold.SessionLineage(
        [_claim("c1", "t1", parent="p-claim"),
         _tool_result("c1", "t1", parent="p-result")])
    assert lineage.parent_of("c1") == "p-result"


def G_tool_result_then_claim_W_fold_T_tool_result_parent_still_wins():
    lineage = lineage_fold.SessionLineage(
        [_tool_result("c1", "t1", parent="p-result"),
         _claim("c1", "t1", parent="p-claim")])
    assert lineage.parent_of("c1") == "p-result"


def G_claim_of_spawn_given_elsewhere_W_fold_T_claim_dropped():
    lineage = lineage_fold.SessionLineage(
        [_claim("c1", "t1", parent="p-claim"),
         _tool_result("c2", "t1", parent="p-result")])
    assert not lineage.knows("c1")
    assert lineage.contradicted("c1")
    assert lineage.parent_of("c2") == "p-result"


def G_uncontradicted_claim_W_fold_T_claim_stands():
    lineage = lineage_fold.SessionLineage([_claim("c1", "t1", parent="p1")])
    assert lineage.knows("c1")
    assert not lineage.contradicted("c1")
    assert lineage.parent_of("c1") == "p1"


def G_unpaired_claim_edge_W_details_T_neither_model_nor_name():
    lineage = lineage_fold.SessionLineage(
        [_spawn("t1", model="opus", name="child"),
         _claim("c1", "t1", paired=False)])
    assert lineage.details_of("c1") == lineage_record.Details(
        model=None, effort=None, name=None)
    assert lineage.knows("c1")


def G_paired_claim_edge_W_details_T_spawn_model_and_name_read():
    lineage = lineage_fold.SessionLineage(
        [_spawn("t1", model="opus", name="child"), _claim("c1", "t1")])
    assert lineage.details_of("c1") == lineage_record.Details(
        model="opus", effort=None, name="child")


def G_tool_result_with_model_W_details_T_resolved_model_beats_spawn():
    lineage = lineage_fold.SessionLineage(
        [_spawn("t1", model="opus", name="child"),
         _tool_result("c1", "t1", model="claude-opus-4")])
    assert lineage.details_of("c1") == lineage_record.Details(
        model="claude-opus-4", effort=None, name="child")


def G_two_spawns_of_type_W_unclaimed_spawns_T_oldest_first():
    lineage = lineage_fold.SessionLineage(
        [_spawn("t1"), _spawn("t2"), _spawn("t3", agent_type="reviewer")])
    unclaimed = lineage.unclaimed_spawns("general")
    assert [spawn.tool_use_id for spawn in unclaimed] == ["t1", "t2"]


def G_claimed_spawn_W_unclaimed_spawns_T_pool_shrinks():
    lineage = lineage_fold.SessionLineage(
        [_spawn("t1"), _spawn("t2"), _claim("c1", "t1")])
    unclaimed = lineage.unclaimed_spawns("general")
    assert [spawn.tool_use_id for spawn in unclaimed] == ["t2"]


def G_unpaired_claim_standing_W_pairing_is_forced_T_false():
    lineage = lineage_fold.SessionLineage(
        [_spawn("t1"), _spawn("t2"), _claim("c1", "t1", paired=False)])
    assert not lineage.pairing_is_forced("general")
    assert lineage.pairing_is_forced("reviewer")


def G_unpaired_claim_replaced_by_tool_result_W_pairing_is_forced_T_true():
    lineage = lineage_fold.SessionLineage(
        [_spawn("t1"), _spawn("t2"), _claim("c1", "t1", paired=False),
         _tool_result("c1", "t1")])
    assert lineage.pairing_is_forced("general")


def G_detail_without_edge_W_details_T_effort_known_alone():
    lineage = lineage_fold.SessionLineage(
        [lineage_record.detail(agent_id="c1", effort="high")])
    assert lineage.details_of("c1") == lineage_record.Details(
        model=None, effort="high", name=None)


def G_two_details_W_details_T_last_written_wins():
    lineage = lineage_fold.SessionLineage(
        [lineage_record.detail(agent_id="c1", effort="low"),
         lineage_record.detail(agent_id="c1", effort="high")])
    assert lineage.details_of("c1").effort == "high"


def G_unknown_agent_W_ask_everything_T_nothing_known():
    lineage = lineage_fold.SessionLineage([])
    assert not lineage.knows("ghost")
    assert lineage.parent_of("ghost") is None
    assert lineage.details_of("ghost") == lineage_record.NOTHING_KNOWN


def G_garbage_records_W_fold_T_ignored_without_raising():
    lineage = lineage_fold.SessionLineage(
        [{"k": "mystery"}, {"nothing": 1}, {"k": "edge"}])
    assert lineage.edges == {}
    assert lineage.details_of("c1") == lineage_record.NOTHING_KNOWN
