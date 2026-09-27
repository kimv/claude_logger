"""Tests for skills/setup/SKILL.md: who can invoke the plugin's setup skill,
and that what it tells Claude to run is there to be run."""

import os

from panel.setup import set_up

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
_SKILL = os.path.join(_REPO_ROOT, "skills", "setup", "SKILL.md")

_FENCE = "---"
_PLUGIN_ROOT = "${CLAUDE_PLUGIN_ROOT}"
_COMMAND = 'python3 "{}/panel/setup/set_up.py"'.format(_PLUGIN_ROOT)


def _parts():
    with open(_SKILL, encoding="utf-8") as handle:
        _, frontmatter, body = handle.read().split(_FENCE, 2)
    return frontmatter, body


def _fields():
    lines = [line for line in _parts()[0].splitlines() if line.strip()]
    return {key.strip(): value.strip()
            for key, value in (line.split(":", 1) for line in lines)}


def G_the_setup_skill_W_read_T_the_frontmatter_is_the_first_line():
    with open(_SKILL, encoding="utf-8") as handle:
        assert handle.readline().strip() == _FENCE


def G_the_setup_skill_W_read_T_named_setup_and_invoked_by_the_user_alone():
    fields = _fields()
    assert fields["name"] == "setup"
    assert fields["disable-model-invocation"] == "true"
    assert fields["description"]


def G_the_setup_skill_W_read_T_it_runs_the_script_under_the_plugin_root():
    assert _COMMAND in _parts()[1]
    assert os.path.abspath(set_up.__file__) == os.path.join(
        _REPO_ROOT, "panel", "setup", "set_up.py")


def G_the_flags_the_skill_names_W_parsed_T_the_script_takes_each():
    body = _parts()[1]
    assert "--remove" in body and "--status-line" in body
    assert set_up.main.__module__ == set_up.__name__
    options = set_up._parser().parse_args(
        ["--remove", "--status-line", "keep"])
    assert (options.remove, options.status_line) == (True, "keep")


def G_the_model_week_flag_the_skill_names_W_parsed_T_the_script_takes_both():
    body = _parts()[1]
    assert "`--model-week on`" in body and "`--model-week off`" in body
    asked = [set_up._parser().parse_args(["--model-week", choice]).model_week
             for choice in ("on", "off")]
    assert asked == ["on", "off"]


def G_the_setup_skill_W_read_T_the_model_week_is_never_turned_on_unasked():
    assert "Never add `--model-week on` otherwise" in _parts()[1]
    assert "model-week on" in _fields()["argument-hint"]
