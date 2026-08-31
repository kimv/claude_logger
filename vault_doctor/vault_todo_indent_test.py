"""`vault.py`'s support for indented TODO items — nested rendering in `todo`
and the `check` warning on anything nested more than one level.

Not a check_notes_integrity rule: nesting past one level is a `vault.py check`
warning, not a commit refusal — see notesStandards.md, "A TODO item nests one
level deep", and vaultDoctor/adrs/checkIntoRefusal.md on why a genuinely new
judgement does not get promoted to a refusal for free.

    cd vault_doctor && python3 -m pytest
"""

import os
import sys

import check_notes_integrity as integrity
from check_notes_integrity_test import _note, _write

sys.path.insert(0, os.path.join(integrity._REPO, ".claude", "skills", "notes"))
import vault  # noqa: E402


def _demo_todo(repo, body):
    _write(repo, "notes/features/demo/demo.md", _note("demo", "The demo feature."))
    _write(repo, "notes/features/demo/demoTODO.md",
           _note("Demo TODO", body, type="index"))
    return vault.load(os.path.join(repo, "notes"))


def G_a_todo_item_has_a_one_level_subitem_W_todo_runs_T_it_is_shown_nested(
        tmp_path, capsys):
    notes = _demo_todo(str(tmp_path),
                        "## Features\n- [ ] [feat] parent item\n"
                        "\t- [ ] [feat] child item\n")

    vault.cmd_todo(notes, feature="demo")

    lines = capsys.readouterr().out.split("\n")
    parent = next(l for l in lines if "parent item" in l)
    child = next(l for l in lines if "child item" in l)
    indent = len(child) - len(child.lstrip(" "))
    assert indent > len(parent) - len(parent.lstrip(" "))


def G_a_todo_item_is_indented_one_level_W_check_runs_T_no_indent_warning(
        tmp_path, capsys):
    notes = _demo_todo(str(tmp_path),
                        "## Features\n- [ ] [feat] parent item\n"
                        "\t- [ ] [feat] child item\n")

    vault.cmd_check(notes)

    assert "indented" not in capsys.readouterr().out


def G_a_todo_item_is_indented_two_levels_W_check_runs_T_it_is_warned_about(
        tmp_path, capsys):
    notes = _demo_todo(str(tmp_path),
                        "## Features\n- [ ] [feat] parent item\n"
                        "\t- [ ] [feat] child item\n"
                        "\t\t- [ ] [bug] grandchild item\n")

    vault.cmd_check(notes)

    out = capsys.readouterr().out
    warning = next(l for l in out.split("\n") if "grandchild item" in l)
    assert "indented 2 levels" in warning
    assert "todos/" in warning


def G_a_subitem_indented_with_spaces_W_todo_runs_T_it_is_shown_nested(
        tmp_path, capsys):
    notes = _demo_todo(str(tmp_path),
                        "## Features\n- [ ] [feat] parent item\n"
                        "    - [ ] [feat] child item\n")

    vault.cmd_todo(notes, feature="demo")

    lines = capsys.readouterr().out.split("\n")
    parent = next(l for l in lines if "parent item" in l)
    child = next(l for l in lines if "child item" in l)
    indent = len(child) - len(child.lstrip(" "))
    assert indent > len(parent) - len(parent.lstrip(" "))


def G_a_subitem_two_levels_deep_in_spaces_W_check_runs_T_it_is_warned_about(
        tmp_path, capsys):
    notes = _demo_todo(str(tmp_path),
                        "## Features\n- [ ] [feat] parent item\n"
                        "    - [ ] [feat] child item\n"
                        "        - [ ] [bug] grandchild item\n")

    vault.cmd_check(notes)

    out = capsys.readouterr().out
    warning = next(l for l in out.split("\n") if "grandchild item" in l)
    assert "indented 2 levels" in warning
