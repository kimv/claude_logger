"""Runs one real Claude Code session from the command line.

    claude -p "<prompt>" --model sonnet --effort low --output-format json

That is the whole answer to "can a Claude agent be run with specific
instructions from the command line": -p makes it non-interactive, --model and
--effort say what it runs as, and --output-format json makes the result an
object carrying the session id, which is what ties a run to the rows it caused.

The session runs in this repo, against the real .claude/settings.local.json, so
the hooks under test are the ones a normal session fires and the rows land in
the real database. It therefore also loads this project's CLAUDE.md and skills.
That is deliberate for now: --bare and --safe-mode would strip that context but
they also skip hooks, which would leave nothing to assert on.

Every run costs tokens. Nothing here is imported by the logger or guardrail
suites, and pytest only reaches it from tests/, so the cost is paid when
somebody runs these tests on purpose.
"""

import json
import shutil
import subprocess

import project_paths

# A session that has not finished in this long is stuck, not slow. Well above
# what a one word reply takes, well below leaving a suite hanging for a person.
RUN_TIMEOUT_SECONDS = 300

# The permission mode the driven session runs under. acceptEdits rather than
# bypassPermissions: these prompts ask for no tool at all, so the narrower mode
# is enough and a prompt cannot silently block the run.
PERMISSION_MODE = "acceptEdits"


def claude_is_available():
    """Whether there is a claude on PATH to drive. Scenarios skip when there is not."""
    return shutil.which("claude") is not None


def build_command(prompt, model, effort):
    """The argument list, split out so a test can assert on it without spending tokens."""
    command = ["claude", "-p", prompt, "--model", model]
    if effort:
        command += ["--effort", effort]
    command += ["--output-format", "json",
                "--permission-mode", PERMISSION_MODE,
                "--disable-slash-commands", "--strict-mcp-config"]
    return command


def run(prompt, model="sonnet", effort="low"):
    """One headless session. Returns (session id, the completed process).

    The session id is None when the run produced no parseable result object —
    a crash, a timeout kill, or a claude that printed something else. A caller
    treats that as a failed run rather than as a missing row, because without
    an id there is no way to tell which rows were this run's.
    """
    completed = subprocess.run(
        build_command(prompt, model, effort),
        cwd=project_paths.REPO_DIR, capture_output=True, text=True,
        timeout=RUN_TIMEOUT_SECONDS)
    return session_id_of(completed), completed


def session_id_of(completed):
    """The session id out of --output-format json, or None if it is not there."""
    try:
        return json.loads(completed.stdout).get("session_id")
    except Exception:
        return None


def failure_detail(completed):
    """Why a run is worth reporting as failed, short enough for an assert message."""
    detail = "claude exited {}".format(completed.returncode)
    if completed.stderr.strip():
        detail += "; stderr: {}".format(completed.stderr.strip()[:300])
    if completed.stdout.strip():
        detail += "; stdout: {}".format(completed.stdout.strip()[:300])
    return detail
