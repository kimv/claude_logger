"""Every test runs under a home directory of its own and no Claude Code config
directory but the one in it, so nothing a hook, the panel or the setup writes
by default lands in the real ones."""

import pytest

_HOME_ENV = "HOME"
_CONFIG_DIR_ENV = "CLAUDE_CONFIG_DIR"


@pytest.fixture(autouse=True)
def home_of_its_own(monkeypatch, tmp_path_factory):
    monkeypatch.setenv(_HOME_ENV, str(tmp_path_factory.mktemp("home")))
    monkeypatch.delenv(_CONFIG_DIR_ENV, raising=False)
