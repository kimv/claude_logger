"""The rules the notes integrity check enforces, one test per rule.

These are unit tests, which this project otherwise does not write — see
notes/features/testing/adrs/e2eOverUnit.md for the rule and the
exception it now carries. The short version: the e2e suite in `tests/` proves
the **wiring** — that a real session asked to commit a broken vault is refused
and that nothing lands — and it costs a paid Claude Code session to do it. The
rules themselves are pure functions of a directory tree, so proving each one
that way would cost a session per rule and prove nothing the wiring test does
not already cover.

Every test builds a throwaway vault under `tmp_path`, breaks exactly one thing,
and asserts that exactly that is reported. `_sound_vault` is the vault that
passes every rule; anything a test does to it is the break under test.

    cd vault_doctor && python3 -m pytest
"""

import os
import sys

import pytest

import check_notes_integrity as integrity

sys.path.insert(0, os.path.join(integrity._REPO, ".claude", "skills", "notes"))
import vault  # noqa: E402


# --- building a vault -----------------------------------------------------
def _write(repo, rel, text):
    path = os.path.join(repo, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def _note(title, body="Some prose.", type="feature", status="active",
          description="What this note covers and when you would need it.",
          extra=""):
    return ("---\ntype: {}\ndescription: {}\nstatus: {}\n{}---\n\n# {}\n\n{}\n"
            .format(type, description, status, extra, title, body))


def _sound_vault(tmp_path):
    """A repo whose vault passes all four rules.

    Every test starts here and breaks one thing, so a failure names the rule
    that fired rather than leaving the reader to work out which of several
    breaks it was.
    """
    repo = str(tmp_path)
    # No wikilinks in here on purpose: a test that removes a note would
    # otherwise break an inbound link as well, and fire two rules where it
    # meant to fire one. The link rule gets its own vault, below.
    _write(repo, "notes/features/demo/demo.md",
           _note("demo", "The demo feature."))
    _write(repo, "notes/features/demo/demoTODO.md",
           _note("Demo TODO", "## Features\n- [ ] [feat] something open",
                 type="index"))
    return repo


def _reported(repo):
    return integrity.check(repo=repo)


def _one(problems):
    """The single problem a test expects, so a second, unintended break is a
    failure rather than something the assertion reads past."""
    assert len(problems) == 1, "wanted one problem, got: {}".format(problems)
    return problems[0]


# --- rule 1: a TODO note in every feature folder --------------------------
def G_every_feature_folder_has_a_TODO_note_W_the_check_runs_T_nothing_is_reported(tmp_path):
    assert _reported(_sound_vault(tmp_path)) == []


def G_a_feature_folder_has_no_TODO_note_W_the_check_runs_T_the_folder_is_named(tmp_path):
    repo = _sound_vault(tmp_path)
    os.remove(os.path.join(repo, "notes/features/demo/demoTODO.md"))

    problem = _one(_reported(repo))

    assert os.path.join("notes", "features", "demo") in problem
    assert "TODO.md" in problem


def G_a_feature_folder_holds_no_notes_at_all_W_the_check_runs_T_it_is_still_reported(tmp_path):
    """The rule reads the filesystem, not the loaded notes, so an empty folder
    is visible. A folder with nothing in it is exactly when the TODO note was
    never written."""
    repo = _sound_vault(tmp_path)
    os.makedirs(os.path.join(repo, "notes/features/empty"))

    problems = _reported(repo)

    assert any(os.path.join("notes", "features", "empty") in p for p in problems)


def G_the_vault_has_no_features_folder_W_the_check_runs_T_it_says_nothing_was_checked(tmp_path):
    repo = str(tmp_path)
    _write(repo, "notes/TODO.md", _note("TODO", type="index"))

    problem = _one(_reported(repo))

    assert "no features folder" in problem


def G_there_is_no_vault_W_the_check_runs_T_it_says_nothing_was_checked(tmp_path):
    problem = _one(_reported(str(tmp_path)))

    assert "no vault" in problem


# --- rule 2: frontmatter --------------------------------------------------
def G_a_note_has_no_frontmatter_W_the_check_runs_T_the_note_is_named(tmp_path):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/adrs/Bare.md", "# Bare\n\nNo frontmatter.\n")

    problem = _one(_reported(repo))

    assert "Bare.md" in problem
    assert "no frontmatter" in problem


def G_frontmatter_starts_on_the_second_line_W_the_check_runs_T_the_blank_line_is_the_problem(tmp_path):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/adrs/Late.md",
           "\n" + _note("Late", type="decision"))

    problem = _one(_reported(repo))

    assert "Late.md" in problem
    assert "not the first line" in problem


def G_frontmatter_carries_no_type_W_the_check_runs_T_the_documented_types_are_listed(tmp_path):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/adrs/Typeless.md",
           "---\ndescription: A note with no type.\nstatus: active\n---\n\n# Typeless\n")

    problem = _one(_reported(repo))

    assert "Typeless.md" in problem
    assert "no `type`" in problem
    for known in vault.TYPES:
        assert known in problem


# --- rule 3: links --------------------------------------------------------
def G_a_link_names_a_note_that_exists_W_the_check_runs_T_nothing_is_reported(tmp_path):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/adrs/Linked.md",
           _note("Linked", "Back to [[demo]].", type="decision"))

    assert _reported(repo) == []


def G_a_link_names_no_note_W_the_check_runs_T_the_broken_target_is_named(tmp_path):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/adrs/Dangling.md",
           _note("Dangling", "See [[Nowhere at all]].", type="decision"))

    problem = _one(_reported(repo))

    assert "Dangling.md" in problem
    assert "[[Nowhere at all]]" in problem


def G_a_broken_link_sits_inside_a_code_fence_W_the_check_runs_T_it_is_not_a_link(tmp_path):
    """`vault.py` blanks fenced blocks before reading links, which is what lets
    the standards notes show literal wikilink syntax. Reusing its parser is
    what buys this — see the ADR on why the rules are not reimplemented."""
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/adrs/Fenced.md",
           _note("Fenced", "```markdown\n[[Nowhere at all]]\n```", type="decision"))

    assert _reported(repo) == []


# --- rule 4: standards ----------------------------------------------------
def G_a_note_name_holds_an_illegal_character_W_the_check_runs_T_the_character_is_named(tmp_path):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/adrs/What now?.md",
           _note("What now", type="decision"))

    problem = _one(_reported(repo))

    assert "'?'" in problem
    assert "illegal character" in problem


def G_two_notes_share_a_name_W_the_check_runs_T_each_names_the_other(tmp_path):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/adrs/Twin.md", _note("Twin", type="decision"))
    _write(repo, "notes/features/demo/todos/Twin.md", _note("Twin", type="todo"))

    problems = _reported(repo)

    assert len(problems) == 2, problems
    assert all("ambiguous" in p for p in problems)
    assert any(os.path.join("adrs", "Twin.md") in p for p in problems)
    assert any(os.path.join("todos", "Twin.md") in p for p in problems)


def G_a_note_declares_an_unknown_type_W_the_check_runs_T_the_documented_types_are_listed(tmp_path):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/adrs/Odd.md", _note("Odd", type="thoughts"))

    problem = _one(_reported(repo))

    assert "'thoughts'" in problem
    for known in vault.TYPES:
        assert known in problem


def G_a_note_declares_an_unknown_status_W_the_check_runs_T_the_documented_statuses_are_listed(tmp_path):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/adrs/Odd.md",
           _note("Odd", type="decision", status="halfway"))

    problem = _one(_reported(repo))

    assert "'halfway'" in problem
    for known in vault.STATUSES:
        assert known in problem


def G_a_feature_folder_has_no_entry_note_W_the_check_runs_T_the_expected_filename_is_named(tmp_path):
    repo = _sound_vault(tmp_path)
    os.remove(os.path.join(repo, "notes/features/demo/demo.md"))

    problems = _reported(repo)

    assert any("demo.md" in p and "entry note" in p for p in problems), problems


def G_a_feature_folder_holds_an_unknown_subfolder_W_the_check_runs_T_the_allowed_ones_are_listed(tmp_path):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/scratch/Stray.md", _note("Stray", type="todo"))

    problem = _one(_reported(repo))

    assert "'scratch'" in problem
    for allowed in vault.SUBFOLDERS:
        assert allowed in problem


def G_a_stray_note_sits_at_a_feature_folder_root_W_the_check_runs_T_the_two_allowed_names_are_given(tmp_path):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/Loose.md", _note("Loose", type="todo"))

    problem = _one(_reported(repo))

    assert "Loose.md" in problem
    assert "demo.md" in problem
    assert "demoTODO.md" in problem


def G_a_TODO_item_opens_with_no_tag_W_the_check_runs_T_the_item_is_quoted(tmp_path):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/demoTODO.md",
           _note("Demo TODO", "## Features\n- [ ] untagged work", type="index"))

    problem = _one(_reported(repo))

    assert "untagged work" in problem
    assert "no tag" in problem


def G_a_TODO_item_carries_an_unknown_tag_W_the_check_runs_T_the_documented_tags_are_listed(tmp_path):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/demoTODO.md",
           _note("Demo TODO", "## Features\n- [ ] [urgent] do it now", type="index"))

    problem = _one(_reported(repo))

    assert "'urgent'" in problem
    for known in vault.TAGS:
        assert known in problem


@pytest.mark.parametrize("tag", vault.TAGS)
def G_a_TODO_item_carries_a_documented_tag_W_the_check_runs_T_it_is_accepted(tmp_path, tag):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/demoTODO.md",
           _note("Demo TODO", "## Features\n- [ ] [{}] work".format(tag),
                 type="index"))

    assert _reported(repo) == []


@pytest.mark.parametrize("marker", vault.MARKERS)
def G_a_TODO_item_carries_a_documented_marker_after_its_tag_W_the_check_runs_T_it_is_accepted(tmp_path, marker):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/demoTODO.md",
           _note("Demo TODO",
                 "## Features\n- [ ] [feat] [{}] work".format(marker),
                 type="index"))

    assert _reported(repo) == []


def G_a_TODO_item_carries_an_unknown_marker_W_the_check_runs_T_the_documented_markers_are_listed(tmp_path):
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/demoTODO.md",
           _note("Demo TODO", "## Features\n- [ ] [feat] [urgent] do it now",
                 type="index"))

    problem = _one(_reported(repo))

    assert "'urgent'" in problem
    assert "marker" in problem
    for known in vault.MARKERS:
        assert known in problem


# --- what it deliberately does not refuse over ----------------------------
def G_an_entry_note_carries_no_description_W_the_check_runs_T_it_is_not_a_refusal(tmp_path):
    """`vault.py check` warns on this. Refusing a commit over it would block on
    a judgement, which is what the drift decision says not to do."""
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/demo.md",
           "---\ntype: feature\nstatus: active\n---\n\n# Demo\n\nNo description.\n")

    assert _reported(repo) == []


def G_a_leaf_note_is_linked_from_nowhere_W_the_check_runs_T_it_is_not_a_refusal(tmp_path):
    """Also a `vault.py check` warning, and also a judgement: an unreachable
    note is worth fixing, and it is not worth refusing a commit over."""
    repo = _sound_vault(tmp_path)
    _write(repo, "notes/features/demo/adrs/Orphan.md", _note("Orphan", type="decision"))

    assert _reported(repo) == []


# --- the vault this repo actually has -------------------------------------
def G_the_repo_vault_W_the_check_runs_T_it_passes():
    """The guard against a rule that refuses a commit on the day it lands.
    Every rule above was chosen so that this stays green."""
    assert integrity.check() == []


# --- the exit code, which is the whole contract ---------------------------
def G_the_vault_is_sound_W_the_script_runs_T_it_exits_zero_and_says_so_on_stdout(
        tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(integrity, "_REPO", _sound_vault(tmp_path))

    with pytest.raises(SystemExit) as exit:
        integrity.main()

    assert exit.value.code == integrity._PASS_EXIT_CODE
    out = capsys.readouterr()
    assert "check_notes_integrity" in out.out
    assert out.err == ""


def G_the_vault_is_broken_W_the_script_runs_T_it_exits_one_and_prints_each_problem_on_stderr(
        tmp_path, monkeypatch, capsys):
    """Everything the hook hands back to Claude goes to stderr, one line per
    problem — the exit code decides, and stderr is the whole explanation."""
    repo = _sound_vault(tmp_path)
    os.remove(os.path.join(repo, "notes/features/demo/demoTODO.md"))
    _write(repo, "notes/features/demo/adrs/Dangling.md",
           _note("Dangling", "See [[Nowhere at all]].", type="decision"))
    monkeypatch.setattr(integrity, "_REPO", repo)

    with pytest.raises(SystemExit) as exit:
        integrity.main()

    assert exit.value.code == integrity._FAIL_EXIT_CODE
    out = capsys.readouterr()
    assert out.out == ""
    assert len(out.err.strip().split("\n")) == 2
