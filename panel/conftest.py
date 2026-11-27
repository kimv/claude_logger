"""Every test runs under a home directory of its own and no Claude Code config
directory but the one in it, so nothing a hook, the panel or the setup writes
by default lands in the real ones. The Claude Code a headless ask would run is
one that is not there, so no test asks the real one unless it hands in a fake.
A test that asks for it runs under an umask that takes nothing away, so a mode
it finds is the one the code gave."""

import json
import os
import sys

import pytest

_HOME_ENV = "HOME"
_CONFIG_DIR_ENV = "CLAUDE_CONFIG_DIR"
_EXECPATH_ENV = "CLAUDE_CODE_EXECPATH"
_TAKES_NOTHING = 0
_EXECUTABLE = 0o700

_FAKE = '''#!{python}
import json, sys, time
stdin = sys.stdin.read()
with open({log!r}, "a") as log:
    log.write(json.dumps({{"argv": sys.argv[1:], "stdin": stdin}}) + "\\n")
time.sleep({delay})
asked = json.loads(stdin.splitlines()[0])
print(json.dumps({{"type": "system", "subtype": "init"}}))
print(json.dumps({{"type": "control_response", "response": {{
    "subtype": "success", "request_id": asked["request_id"],
    "response": {{"rate_limits": json.loads({rate_limits!r})}}}}}}))
'''


@pytest.fixture(autouse=True)
def home_of_its_own(monkeypatch, tmp_path_factory):
    monkeypatch.setenv(_HOME_ENV, str(tmp_path_factory.mktemp("home")))
    monkeypatch.delenv(_CONFIG_DIR_ENV, raising=False)
    monkeypatch.setenv(_EXECPATH_ENV, str(
        tmp_path_factory.mktemp("no_claude") / "claude"))


@pytest.fixture
def umask_taking_nothing():
    previous = os.umask(_TAKES_NOTHING)
    yield
    os.umask(previous)


class FakeClaude:
    """A `claude` that answers the get_usage request with one `rate_limits`
    body after `delay` seconds, and writes down every run of it."""

    def __init__(self, folder):
        self.path = str(folder / "claude")
        self._log = str(folder / "claude.calls")

    def answers(self, rate_limits, delay=0):
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write(_FAKE.format(
                python=sys.executable, log=self._log, delay=delay,
                rate_limits=json.dumps(rate_limits)))
        os.chmod(self.path, _EXECUTABLE)
        return self

    def calls(self):
        if not os.path.exists(self._log):
            return []
        with open(self._log, encoding="utf-8") as handle:
            return [json.loads(line) for line in handle]


@pytest.fixture
def fake_claude(tmp_path_factory, monkeypatch):
    fake = FakeClaude(tmp_path_factory.mktemp("fake_claude"))
    monkeypatch.setenv(_EXECPATH_ENV, fake.path)
    return fake
