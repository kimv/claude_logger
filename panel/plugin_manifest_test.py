"""Tests for .claude-plugin/: the plugin's manifest, the marketplace that
lists it, and the licence the manifest names."""

import json
import os
import re

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MANIFEST_DIR = os.path.join(_REPO_ROOT, ".claude-plugin")
_LICENCE_FILE = os.path.join(_REPO_ROOT, "LICENSE")

_RELEASE_VERSION = re.compile(r"\d+\.\d+\.\d+")
_REPO_ROOT_SOURCE = "./"
_LICENCE = "MIT"
_LICENCE_TITLE = "MIT License"


def _manifest(name):
    with open(os.path.join(_MANIFEST_DIR, name), encoding="utf-8") as handle:
        return json.load(handle)


def G_plugin_manifest_W_read_T_names_a_release_version():
    assert _RELEASE_VERSION.fullmatch(_manifest("plugin.json")["version"])


def G_marketplace_W_read_T_lists_this_plugin_alone_at_the_repo_root():
    listed = _manifest("marketplace.json")["plugins"]
    assert [(plugin["name"], plugin["source"]) for plugin in listed] == [
        (_manifest("plugin.json")["name"], _REPO_ROOT_SOURCE)]


def G_plugin_manifest_W_read_T_the_licence_it_names_is_the_one_in_the_repo():
    assert _manifest("plugin.json")["license"] == _LICENCE
    with open(_LICENCE_FILE, encoding="utf-8") as handle:
        licence = handle.read()
    assert licence.startswith(_LICENCE_TITLE + "\n")
    assert "Copyright (c) " in licence
    assert _manifest("plugin.json")["author"]["name"] in licence
