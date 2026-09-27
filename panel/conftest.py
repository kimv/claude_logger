"""Every test runs under a home directory of its own, so nothing a hook or the
panel writes by default lands in the real one."""

import pytest

_HOME_ENV = "HOME"


@pytest.fixture(autouse=True)
def home_of_its_own(monkeypatch, tmp_path_factory):
    monkeypatch.setenv(_HOME_ENV, str(tmp_path_factory.mktemp("home")))
