"""Tests for the state the guardrail compares.

Naming: G_<premise>_W_<action>_T_<assert>, as in the logger's tests.

Everything writes a real little vault under pytest's tmp_path and asserts on
what is read back, because the behaviour under test is exactly file behaviour:
that a snapshot is written once, that a state survives a round trip, that a
missing TODO.md does not raise.

Expected values are spelled out literally rather than imported from the module
under test, so a changed constant fails a test instead of being followed.
"""

import json
import os

import vault_state

SESSION_ID = "session-7"
OTHER_SESSION_ID = "session-8"

TODO = """---
type: index
---

# TODO

## Bugs
- [ ] Hooks fail when the project dir is wrong
- [x] Do not remove items from the todo list

## Features
- [ ] Register the SessionEnd hook
"""

ITEMS = ["Hooks fail when the project dir is wrong",
         "Do not remove items from the todo list",
         "Register the SessionEnd hook"]


def make_vault(tmp_path, todo=TODO, notes=("Project overview.md",)):
    vault = tmp_path / "notes"
    (vault / "features" / "hook").mkdir(parents=True)
    (vault / "TODO.md").write_text(todo)
    for name in notes:
        (vault / name).write_text("---\ntype: guide\n---\n\n# Note\n")
    return str(vault)


def G_a_todo_list_W_items_are_read_T_every_checkbox_line_is_returned():
    assert vault_state.todo_items(TODO) == ITEMS


def G_a_ticked_and_an_open_item_W_items_are_read_T_the_tick_is_discarded():
    assert vault_state.todo_items("- [ ] one\n- [x] one") == ["one", "one"]


def G_an_item_reflowed_over_two_spaces_W_items_are_read_T_it_normalizes():
    assert vault_state.todo_items("- [ ] a   long    item") == ["a long item"]


def G_a_line_that_is_not_a_checkbox_W_items_are_read_T_it_is_ignored():
    assert vault_state.todo_items("## Bugs\n- a bullet\ntext") == []


def G_a_vault_W_its_state_is_read_T_it_holds_the_items_and_the_note_paths(tmp_path):
    vault = make_vault(tmp_path)
    state = vault_state.read_state(vault)
    assert state["todo_items"] == ITEMS
    assert state["notes"] == ["Project overview.md", "TODO.md"]


def G_a_vault_with_a_dot_folder_W_its_state_is_read_T_the_dot_folder_is_skipped(tmp_path):
    vault = make_vault(tmp_path)
    obsidian = os.path.join(vault, ".obsidian")
    os.mkdir(obsidian)
    open(os.path.join(obsidian, "workspace.md"), "w").write("x")
    assert vault_state.read_state(vault)["notes"] == ["Project overview.md",
                                                      "TODO.md"]


def G_a_feature_todo_file_W_its_state_is_read_T_its_items_join_the_root_ones(tmp_path):
    vault = make_vault(tmp_path)
    hook_todo = os.path.join(vault, "features", "hook", "hookTODO.md")
    with open(hook_todo, "w") as fh:
        fh.write("---\ntype: index\n---\n\n## Bugs\n- [ ] [bug] wiring breaks\n")
    state = vault_state.read_state(vault)
    assert state["todo_items"] == ITEMS + ["[bug] wiring breaks"]
    assert "features/hook/hookTODO.md" in state["notes"]


def G_a_note_whose_name_only_mentions_todo_W_its_state_is_read_T_it_is_not_treated_as_a_todo_file(tmp_path):
    vault = make_vault(tmp_path)
    (tmp_path / "notes" / "Todoist notes.md").write_text(
        "---\ntype: guide\n---\n\n- [ ] not counted\n")
    state = vault_state.read_state(str(tmp_path / "notes"))
    assert state["todo_items"] == ITEMS


def G_a_vault_without_a_todo_file_W_its_state_is_read_T_it_holds_no_items(tmp_path):
    vault = str(tmp_path / "empty")
    os.mkdir(vault)
    assert vault_state.read_state(vault) == {"todo_items": [], "notes": []}


def G_no_snapshot_yet_W_one_is_written_T_it_reads_back_whole(tmp_path):
    root = str(tmp_path / "snapshots")
    state = vault_state.read_state(make_vault(tmp_path))
    assert vault_state.write_snapshot(SESSION_ID, state, root) is True
    assert vault_state.read_snapshot(SESSION_ID, root) == state


def G_a_snapshot_already_written_W_a_second_is_written_T_the_first_survives(tmp_path):
    root = str(tmp_path / "snapshots")
    vault_state.write_snapshot(SESSION_ID, {"todo_items": ["one"], "notes": []},
                               root)
    assert vault_state.write_snapshot(SESSION_ID, {"todo_items": [], "notes": []},
                                      root) is False
    assert vault_state.read_snapshot(SESSION_ID, root)["todo_items"] == ["one"]


def G_a_snapshot_for_another_session_W_this_session_is_read_T_nothing_is_found(tmp_path):
    root = str(tmp_path / "snapshots")
    vault_state.write_snapshot(OTHER_SESSION_ID, {"todo_items": [], "notes": []},
                               root)
    assert vault_state.read_snapshot(SESSION_ID, root) is None


def G_a_half_written_snapshot_W_it_is_read_T_none_comes_back(tmp_path):
    root = tmp_path / "snapshots"
    root.mkdir()
    (root / (SESSION_ID + ".json")).write_text('{"todo_items": ["a"')
    assert vault_state.read_snapshot(SESSION_ID, str(root)) is None


def G_an_unwritable_snapshot_root_W_a_snapshot_is_written_T_it_reports_failure(tmp_path):
    blocked = tmp_path / "blocked"
    blocked.write_text("not a directory")
    assert vault_state.write_snapshot(
        SESSION_ID, {"todo_items": [], "notes": []},
        str(blocked / "snapshots")) is False


def G_an_unchanged_vault_W_states_are_compared_T_nothing_is_missing():
    state = {"todo_items": ["one", "two"], "notes": ["A.md"]}
    assert vault_state.missing(state, dict(state)) == ([], [])


def G_a_removed_item_W_states_are_compared_T_that_item_is_missing():
    old = {"todo_items": ["one", "two"], "notes": []}
    new = {"todo_items": ["two"], "notes": []}
    assert vault_state.missing(old, new) == (["one"], [])


def G_two_identical_items_W_one_is_removed_T_one_is_still_missing():
    old = {"todo_items": ["one", "one"], "notes": []}
    new = {"todo_items": ["one"], "notes": []}
    assert vault_state.missing(old, new) == (["one"], [])


def G_a_deleted_note_W_states_are_compared_T_that_note_is_missing():
    old = {"todo_items": [], "notes": ["A.md", "B.md"]}
    new = {"todo_items": [], "notes": ["A.md"]}
    assert vault_state.missing(old, new) == ([], ["B.md"])


def G_an_added_item_and_note_W_states_are_compared_T_nothing_is_missing():
    old = {"todo_items": ["one"], "notes": ["A.md"]}
    new = {"todo_items": ["one", "two"], "notes": ["A.md", "B.md"]}
    assert vault_state.missing(old, new) == ([], [])


def G_a_snapshot_missing_its_keys_W_states_are_compared_T_nothing_is_missing():
    assert vault_state.missing({}, {}) == ([], [])
