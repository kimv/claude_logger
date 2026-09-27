"""Tests for .claude-plugin/: the plugin's manifest, and the marketplace that
lists it."""

import json
import os
import re

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MANIFEST_DIR = os.path.join(_REPO_ROOT, ".claude-plugin")

_RELEASE_VERSION = re.compile(r"\d+\.\d+\.\d+")
_REPO_ROOT_SOURCE = "./"


def _manifest(name):
    with open(os.path.join(_MANIFEST_DIR, name), encoding="utf-8") as handle:
        return json.load(handle)


def G_plugin_manifest_W_read_T_names_a_release_version():
    assert _RELEASE_VERSION.fullmatch(_manifest("plugin.json")["version"])


def G_marketplace_W_read_T_lists_this_plugin_alone_at_the_repo_root():
    listed = _manifest("marketplace.json")["plugins"]
    assert [(plugin["name"], plugin["source"]) for plugin in listed] == [
        (_manifest("plugin.json")["name"], _REPO_ROOT_SOURCE)]
