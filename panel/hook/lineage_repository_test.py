"""Tests for panel.hook.lineage_repository: the sidecar file, cap and prune."""

import json
import os
import threading
import time

from panel.hook import lineage_fold
from panel.hook import lineage_record
from panel.hook import lineage_repository


def _spawns_on_disk(root, session_id):
    return lineage_fold.spawns(lineage_repository.read(root, session_id).records)


def _flood(root, worker):
    for index in range(25):
        lineage_repository.record_detail(
            root, "s1", "a{}-{}".format(worker, index), "high")


def G_spawn_claim_and_result_W_read_T_resolved_parent_and_details(tmp_path):
    root = str(tmp_path)
    lineage_repository.record_spawn(root, "s1", tool_use_id="t1", spawner=None,
                                    agent_type="general", model="opus",
                                    name="kid")
    lineage_repository.record_edge(root, "s1", agent_id="c1", parent=None,
                                   tool_use_id="t1",
                                   source=lineage_record.SOURCE_CLAIM)
    lineage_repository.record_edge(root, "s1", agent_id="c1", parent="p1",
                                   tool_use_id="t1",
                                   source=lineage_record.SOURCE_TOOL_RESULT,
                                   model="claude-opus-4")
    lineage = lineage_repository.read(root, "s1")
    assert lineage.parent_of("c1") == "p1"
    assert lineage.details_of("c1") == lineage_record.Details(
        model="claude-opus-4", effort=None, name="kid")


def G_huge_name_W_append_T_name_shed_model_and_type_kept(tmp_path):
    root = str(tmp_path)
    assert lineage_repository.record_spawn(
        root, "s1", tool_use_id="t1", spawner=None, agent_type="general",
        model="opus", name="n" * 2000)
    spawn = _spawns_on_disk(root, "s1")[0]
    assert spawn.name is None
    assert spawn.model == "opus"
    assert spawn.agent_type == "general"


def G_huge_name_and_model_W_append_T_shed_in_order_type_survives(tmp_path):
    root = str(tmp_path)
    assert lineage_repository.record_spawn(
        root, "s1", tool_use_id="t1", spawner=None, agent_type="general",
        model="m" * 2000, name="n" * 600)
    spawn = _spawns_on_disk(root, "s1")[0]
    assert spawn.name is None
    assert spawn.model is None
    assert spawn.agent_type == "general"


def G_capped_appends_W_read_file_T_lines_whole_and_under_cap(tmp_path):
    root = str(tmp_path)
    lineage_repository.record_spawn(root, "s1", tool_use_id="t1", spawner=None,
                                    name="n" * 2000)
    lineage_repository.record_detail(root, "s1", "a1", "high")
    lines = (tmp_path / "s1.jsonl").read_bytes().splitlines(keepends=True)
    assert len(lines) == 2
    for line in lines:
        assert len(line) <= 1024
        assert line.endswith(b"\n")
        json.loads(line)


def G_oversized_required_field_W_append_T_refused_nothing_written(tmp_path):
    ok = lineage_repository.record_spawn(
        str(tmp_path), "s1", tool_use_id="t" * 2000, spawner=None)
    assert ok is False
    assert not (tmp_path / "s1.jsonl").exists()


def G_stale_sidecar_W_append_T_old_unlinked_rest_spared(tmp_path):
    root = str(tmp_path)
    lineage_repository.record_detail(root, "old", "a1", "high")
    lineage_repository.record_detail(root, "fresh", "a1", "high")
    (tmp_path / "keep.txt").write_text("kept")
    stale = time.time() - 3 * 24 * 60 * 60
    os.utime(tmp_path / "old.jsonl", (stale, stale))
    os.utime(tmp_path / "keep.txt", (stale, stale))
    lineage_repository.record_detail(root, "s1", "a1", "high")
    assert not (tmp_path / "old.jsonl").exists()
    assert (tmp_path / "fresh.jsonl").exists()
    assert (tmp_path / "keep.txt").exists()


def G_unsafe_session_id_W_record_and_read_T_same_reduced_file(tmp_path):
    root = str(tmp_path)
    assert lineage_repository.record_detail(root, "a/b c!", "a1", "high")
    assert (tmp_path / "a_b_c_.jsonl").exists()
    lineage = lineage_repository.read(root, "a/b c!")
    assert lineage.details_of("a1").effort == "high"


def G_blank_root_or_session_W_append_T_refused(tmp_path):
    assert lineage_repository.record_detail("", "s1", "a1", "high") is False
    assert lineage_repository.record_detail(
        str(tmp_path), "", "a1", "high") is False
    assert list(tmp_path.iterdir()) == []


def G_interleaved_appends_W_read_T_every_record_readable(tmp_path):
    root = str(tmp_path)
    threads = [threading.Thread(target=_flood, args=(root, worker))
               for worker in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    lines = (tmp_path / "s1.jsonl").read_bytes().splitlines()
    assert len(lines) == 100
    agent_ids = {json.loads(line)["agent_id"] for line in lines}
    assert agent_ids == {"a{}-{}".format(worker, index)
                         for worker in range(4) for index in range(25)}


def G_missing_file_W_read_T_empty_lineage(tmp_path):
    lineage = lineage_repository.read(str(tmp_path), "ghost")
    assert not lineage.knows("a1")
    assert lineage.details_of("a1") == lineage_record.NOTHING_KNOWN


def G_garbage_lines_W_read_T_good_records_survive(tmp_path):
    root = str(tmp_path)
    lineage_repository.record_detail(root, "s1", "a1", "high")
    with open(tmp_path / "s1.jsonl", "ab") as sidecar:
        sidecar.write(b'{"half": \n[1,2]\n')
    lineage = lineage_repository.read(root, "s1")
    assert lineage.details_of("a1").effort == "high"
