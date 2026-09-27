"""Every test runs under a home directory of its own and no Claude Code config
directory but the one in it, so nothing a hook, the panel or the setup writes
by default lands in the real ones. A test that asks for it runs under an umask
that takes nothing away, so a mode it finds is the one the code gave."""

import os

import pytest

_HOME_ENV = "HOME"
_CONFIG_DIR_ENV = "CLAUDE_CONFIG_DIR"
_TAKES_NOTHING = 0


@pytest.fixture(autouse=True)
def home_of_its_own(monkeypatch, tmp_path_factory):
    monkeypatch.setenv(_HOME_ENV, str(tmp_path_factory.mktemp("home")))
    monkeypatch.delenv(_CONFIG_DIR_ENV, raising=False)


@pytest.fixture
def umask_taking_nothing():
    previous = os.umask(_TAKES_NOTHING)
    yield
    os.umask(previous)
