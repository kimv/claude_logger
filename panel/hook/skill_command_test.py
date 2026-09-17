"""Tests for which typed slash command counts as a skill being invoked.

The personal and plugin lookups are redirected at tmp_path for every test, so
a run answers from directories this file built rather than from whatever Kim
has installed; the project location takes its root from the payload already.
Most tests assert None, because a `/clear` logged as a skill is a line that lies.
"""

import os

import pytest

from panel.hook import skill_command

PLUGIN_SKILL = "mattpocock-skills:tdd"
PERSONAL_SKILL = "worktree"
PROJECT_SKILL = "greeting"


def _write_skill(directory):
    """A SKILL.md at that directory, parents included, as a real skill has."""
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, "SKILL.md")
    with open(path, "w") as handle:
        handle.write("# a skill\n")
    return path


@pytest.fixture
def locations(tmp_path, monkeypatch):
    """The personal and plugin lookups pointed at a tmp_path of our own."""
    personal = tmp_path / "personal"
    plugins = tmp_path / "plugins"
    _write_skill(str(personal / PERSONAL_SKILL))
    _write_skill(str(plugins / "market" / "mattpocock-skills" / "1.0.0"
                     / "skills" / "tdd"))
    monkeypatch.setattr(
        skill_command, "_PERSONAL_SKILL",
        os.path.join(str(personal), "{}", "SKILL.md"))
    monkeypatch.setattr(
        skill_command, "_PLUGIN_SKILL_GLOB",
        os.path.join(str(plugins), "*", "*", "*", "skills", "**", "{}",
                     "SKILL.md"))
    return tmp_path


@pytest.fixture
def project_dir(tmp_path):
    """A project root holding one skill, the shape a payload's cwd names."""
    root = tmp_path / "project"
    _write_skill(str(root / ".claude" / "skills" / PROJECT_SKILL))
    return str(root)


def G_a_wildcard_is_typed_W_the_prompt_is_resolved_T_it_is_not_a_skill(locations):
    assert skill_command.resolve("/*") is None


def G_a_wildcard_scopes_a_plugin_W_the_prompt_is_resolved_T_it_is_not_a_skill(locations):
    assert skill_command.resolve("/mattpocock-skills:*") is None


def G_a_character_class_is_typed_W_the_prompt_is_resolved_T_it_is_not_a_skill(locations):
    assert skill_command.resolve("/[a-z]dd") is None


def G_a_single_character_wildcard_is_typed_W_the_prompt_is_resolved_T_it_is_not_a_skill(locations):
    assert skill_command.resolve("/td?") is None


def G_a_plugin_holds_the_skill_W_its_name_is_typed_T_it_resolves_spelled_as_typed(locations):
    assert skill_command.resolve("/" + PLUGIN_SKILL) == PLUGIN_SKILL


def G_the_personal_directory_holds_it_W_its_name_is_typed_T_it_resolves(locations):
    assert skill_command.resolve("/" + PERSONAL_SKILL) == PERSONAL_SKILL


def G_the_project_holds_it_W_its_name_is_typed_T_it_resolves(locations, project_dir):
    assert skill_command.resolve(
        "/" + PROJECT_SKILL, project_dir) == PROJECT_SKILL


def G_the_project_holds_it_W_no_project_dir_is_given_T_it_is_not_a_skill(locations):
    assert skill_command.resolve("/" + PROJECT_SKILL) is None


def G_a_skill_takes_arguments_W_the_prompt_is_resolved_T_the_name_is_the_first_word(locations):
    assert skill_command.resolve(
        "/" + PERSONAL_SKILL + " start some-slug") == PERSONAL_SKILL


def G_a_built_in_is_typed_W_the_prompt_is_resolved_T_it_is_not_a_skill(locations):
    assert skill_command.resolve("/context") is None


def G_a_prompt_merely_contains_a_slash_W_it_is_resolved_T_it_is_not_a_skill(locations):
    assert skill_command.resolve("what does hook/skill_command.py do?") is None


def G_a_path_is_pasted_W_it_is_resolved_T_it_is_not_a_skill(locations):
    assert skill_command.resolve("/home/kim/dev/claude_harness") is None


def G_a_relative_directory_is_typed_W_it_is_resolved_T_it_is_not_a_skill(locations):
    assert skill_command.resolve("/..") is None


def G_a_bare_slash_is_typed_W_it_is_resolved_T_it_is_not_a_skill(locations):
    assert skill_command.resolve("/") is None


def G_the_prompt_is_not_a_string_W_it_is_resolved_T_it_is_not_a_skill(locations):
    assert skill_command.resolve(None) is None


def G_a_plugin_files_the_skill_under_a_category_W_its_name_is_typed_T_it_resolves(
        locations):
    _write_skill(str(locations / "plugins" / "market" / "mattpocock-skills"
                     / "1.0.0" / "skills" / "engineering" / "code-review"))
    typed = "mattpocock-skills:code-review"
    assert skill_command.resolve("/" + typed) == typed


def G_a_session_working_below_the_project_root_W_a_project_skill_is_typed_T_it_resolves(
        locations, project_dir):
    below = os.path.join(project_dir, "panel", "hook")
    os.makedirs(below)
    assert skill_command.resolve("/" + PROJECT_SKILL, below) == PROJECT_SKILL
    assert skill_command.resolve("/nosuchskill", below) is None
