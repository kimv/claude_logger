"""Tests for the hook pair that refuses a stop after something went missing.

Naming: G_<premise>_W_<action>_T_<assert>, as in the logger's tests.

Each test drives handle() with a real little vault and a real snapshot root
under pytest's tmp_path, since what is being tested is the decision the hook
makes about files: what a snapshot taken at session start says about the vault
at the end of a turn. The log is written to tmp_path too, so a violation can be
read back without touching the daily log.

Expected values are spelled out literally rather than imported from the module
under test, so a changed message fails a test instead of being followed.
"""

import os

import guardrail_hook
import vault_state
from logger import LogsConfig

SESSION_ID = "session-7"
BLOCK = 2
PASS = 0

TODO = """---
type: index
---

# TODO

## Bugs
- [ ] Hooks fail when the project dir is wrong

# To test
- [ ] Register the SessionEnd hook

## Features
- [ ] Save to db table instead of file
"""


def make_vault(tmp_path, todo=TODO):
    vault = tmp_path / "notes"
    vault.mkdir()
    (vault / "TODO.md").write_text(todo)
    (vault / "Project overview.md").write_text("---\ntype: guide\n---\n\n# P\n")
    return str(vault)


def create_test_config(tmp_path):
    """A config writing its log and its lineage inside tmp_path."""
    return LogsConfig(file_name_override="guardrail_test",
                      root_path_override=str(tmp_path / "logs"),
                      lineage_root_override=str(tmp_path / "lineage"))


class Session:
    """A started session: the vault it snapshotted, and the stop that follows."""

    def __init__(self, tmp_path, todo=TODO):
        self.tmp_path = tmp_path
        self.vault = make_vault(tmp_path, todo)
        self.root = str(tmp_path / "snapshots")
        self.config = create_test_config(tmp_path)
        self.start()

    def start(self, session_id=SESSION_ID):
        return self.run({"hook_event_name": "SessionStart",
                         "session_id": session_id})

    def stop(self, session_id=SESSION_ID, stop_hook_active=False):
        return self.run({"hook_event_name": "Stop",
                         "session_id": session_id,
                         "stop_hook_active": stop_hook_active})

    def run(self, payload):
        return guardrail_hook.handle(payload, vault=self.vault,
                                     snapshot_root=self.root,
                                     config=self.config)

    def write_todo(self, text):
        with open(os.path.join(self.vault, "TODO.md"), "w") as todo:
            todo.write(text)

    def log_lines(self):
        try:
            with open(self.config.file_name) as log_file:
                return log_file.read().splitlines()
        except IOError:
            return []


def G_a_session_starting_W_the_hook_runs_T_the_vault_is_snapshotted(tmp_path):
    session = Session(tmp_path)
    snapshot = vault_state.read_snapshot(SESSION_ID, session.root)
    assert snapshot["todo_items"] == ["Hooks fail when the project dir is wrong",
                                      "Register the SessionEnd hook",
                                      "Save to db table instead of file"]
    assert snapshot["notes"] == ["Project overview.md", "TODO.md"]


def G_a_snapshotted_session_W_it_starts_again_T_the_first_snapshot_survives(tmp_path):
    session = Session(tmp_path)
    session.write_todo("- [ ] only this one\n")
    session.start()
    assert vault_state.read_snapshot(SESSION_ID, session.root)["todo_items"] == [
        "Hooks fail when the project dir is wrong",
        "Register the SessionEnd hook",
        "Save to db table instead of file"]


def G_an_untouched_vault_W_the_session_stops_T_the_stop_is_allowed(tmp_path):
    assert Session(tmp_path).stop() == (PASS, None)


def G_a_removed_item_W_the_session_stops_T_the_stop_is_blocked(tmp_path):
    session = Session(tmp_path)
    session.write_todo(TODO.replace(
        "- [ ] Register the SessionEnd hook\n", ""))
    exit_code, message = session.stop()
    assert exit_code == BLOCK
    assert "Register the SessionEnd hook" in message
    assert "Restore them before finishing." in message


def G_a_ticked_off_item_W_the_session_stops_T_the_stop_is_allowed(tmp_path):
    session = Session(tmp_path)
    session.write_todo(TODO.replace("- [ ] Register", "- [x] Register"))
    assert session.stop() == (PASS, None)


def G_an_item_moved_to_another_section_W_the_session_stops_T_the_stop_is_allowed(tmp_path):
    session = Session(tmp_path)
    moved = TODO.replace("- [ ] Save to db table instead of file\n", "")
    moved = moved.replace("# To test\n",
                          "# To test\n- [ ] Save to db table instead of file\n")
    session.write_todo(moved)
    assert session.stop() == (PASS, None)


def G_an_added_item_W_the_session_stops_T_the_stop_is_allowed(tmp_path):
    session = Session(tmp_path)
    session.write_todo(TODO + "- [ ] something new\n")
    assert session.stop() == (PASS, None)


def G_a_deleted_note_W_the_session_stops_T_the_stop_is_blocked(tmp_path):
    session = Session(tmp_path)
    os.remove(os.path.join(session.vault, "Project overview.md"))
    exit_code, message = session.stop()
    assert exit_code == BLOCK
    assert "notes/Project overview.md" in message


def G_a_removed_item_W_the_stop_was_already_blocked_once_T_it_is_allowed_through(tmp_path):
    session = Session(tmp_path)
    session.write_todo("")
    assert session.stop(stop_hook_active=True) == (PASS, None)


def G_a_removed_item_W_the_session_stops_T_a_violation_is_logged(tmp_path):
    session = Session(tmp_path)
    session.write_todo(TODO.replace(
        "- [ ] Register the SessionEnd hook\n", ""))
    session.stop()
    log = "\n".join(session.log_lines())
    assert "Guardrail Violation" in log
    assert "1 todo item(s) and 0 note(s) missing since session start" in log
    assert "stop blocked" in log


def G_a_session_with_no_snapshot_W_it_stops_T_the_stop_is_allowed(tmp_path):
    session = Session(tmp_path)
    session.write_todo("")
    assert session.stop(session_id="never-started") == (PASS, None)


def G_a_payload_with_no_session_id_W_the_hook_runs_T_it_does_nothing(tmp_path):
    session = Session(tmp_path)
    assert session.run({"hook_event_name": "Stop"}) == (PASS, None)


def G_an_event_the_guardrail_does_not_watch_W_the_hook_runs_T_it_does_nothing(tmp_path):
    session = Session(tmp_path)
    assert session.run({"hook_event_name": "SubagentStop",
                        "session_id": SESSION_ID}) == (PASS, None)


def G_an_empty_payload_W_the_hook_runs_T_it_does_nothing(tmp_path):
    assert Session(tmp_path).run({}) == (PASS, None)
