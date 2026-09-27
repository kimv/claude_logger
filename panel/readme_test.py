"""Tests for README.md: every command, path and address it tells a user is
the one the code and the manifests use."""

import json
import os

from panel import config, launcher, options, private_folder
from panel.hook import usage_endpoint
from panel.repository import schema_version
from panel.setup import command_link, model_week, set_up

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MANIFEST_DIR = os.path.join(_REPO_ROOT, ".claude-plugin")

_REPO = "https://github.com/"
_SKILL = "setup"
_HOME = "~/{}/".format(config.HOME_DIR_NAME)


def _readme():
    with open(os.path.join(_REPO_ROOT, "README.md"),
              encoding="utf-8") as handle:
        return handle.read()


def _manifest(name):
    with open(os.path.join(_MANIFEST_DIR, name), encoding="utf-8") as handle:
        return json.load(handle)


def _installed_as():
    """`<plugin>@<marketplace>`, as the manifests name the two."""
    return "{}@{}".format(_manifest("plugin.json")["name"],
                          _manifest("marketplace.json")["name"])


def _flag_as_typed(flag):
    """A flag of the script as the skill's argument: `--remove` is typed
    `remove`."""
    return flag.lstrip("-")


def G_the_readme_W_read_T_it_installs_the_plugin_the_manifests_name():
    repository = _manifest("plugin.json")["repository"]
    assert repository.startswith(_REPO)
    assert "/plugin marketplace add {}\n".format(
        repository[len(_REPO):]) in _readme()
    assert "/plugin install {}\n".format(_installed_as()) in _readme()


def G_the_readme_W_read_T_it_updates_and_uninstalls_under_the_same_names():
    marketplace = _manifest("marketplace.json")["name"]
    readme = _readme()
    assert "/plugin marketplace update {}\n".format(marketplace) in readme
    assert "/plugin marketplace remove {}\n".format(marketplace) in readme
    assert "/plugin uninstall {}\n".format(_installed_as()) in readme


def G_the_readme_W_read_T_the_setup_is_the_skill_the_plugin_ships():
    command = "/{}:{}".format(_manifest("plugin.json")["name"], _SKILL)
    assert os.path.isfile(os.path.join(_REPO_ROOT, "skills", _SKILL,
                                       "SKILL.md"))
    assert command + "\n" in _readme()
    assert "{} remove\n".format(command) in _readme()


def G_the_readme_W_read_T_the_model_week_is_turned_on_and_off_as_the_script_is(
        ):
    command = "/{}:{} {}".format(_manifest("plugin.json")["name"], _SKILL,
                                 _flag_as_typed(model_week.FLAG))
    for choice in model_week.CHOICES:
        assert "{} {}\n".format(command, choice) in _readme()
        assert set_up._parser().parse_args(
            [model_week.FLAG, choice]).model_week == choice


def G_the_readme_W_read_T_it_names_the_address_the_token_is_sent_to():
    assert "`{}`".format(usage_endpoint.URL) in _readme()
    assert "`~/.claude/.credentials.json`" in _readme()


def G_the_readme_W_read_T_the_panel_is_started_as_the_setup_links_it():
    readme = _readme()
    assert "\n{}\n".format(command_link.NAME) in readme
    assert "`python3 {}{}`".format(_HOME, launcher.PANEL) in readme


def G_the_readme_W_read_T_the_data_is_where_the_code_keeps_it():
    readme = _readme()
    assert "`{}`".format(_HOME) in readme
    assert "`{}{}/`".format(_HOME, set_up.BACKUP_DIR) in readme
    assert "`{}`".format(launcher.PREVIOUS_STATUS_LINE_FILE) in readme
    assert "rm -r {}\n".format(_HOME.rstrip("/")) in readme
    assert options.path().endswith(os.path.join(config.HOME_DIR_NAME,
                                                "options.json"))


def G_the_readme_W_read_T_the_folder_has_the_mode_the_code_makes_it_with():
    readme = _readme()
    assert "with mode `{:o}`".format(private_folder.MODE) in readme
    assert "chmod {:o} {}\n".format(
        private_folder.MODE, _HOME.rstrip("/")) in readme
    assert "default permissions" not in readme


def G_the_readme_W_read_T_the_next_database_is_named_as_the_code_names_it():
    assert "`db/{}`".format(schema_version.file_name(
        schema_version.VERSION + 1)) in _readme()


def G_the_readme_W_read_T_the_licence_it_links_is_the_manifests():
    assert "[{}](LICENSE)".format(
        _manifest("plugin.json")["license"]) in _readme()
