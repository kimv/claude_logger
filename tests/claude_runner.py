"""Runs one real Claude Code session from the command line.

    claude -p "<prompt>" --model sonnet --effort low --output-format json

That is the whole answer to "can a Claude agent be run with specific
instructions from the command line": -p makes it non-interactive, --model and
--effort say what it runs as, and --output-format json makes the result an
object carrying the session id, which is what ties a run to the rows it caused.

The session runs in this repo, against the real .claude/settings.json, so
the hooks under test are the ones a normal session fires. It therefore also
loads this project's CLAUDE.md. That is deliberate for now: --bare and
--safe-mode would strip that context but they also skip hooks, which would
leave nothing to assert on.

Skills are the one part of that context a caller chooses, through
skills_enabled. --disable-slash-commands does more than its name says: it takes
the Skill tool away entirely, so a session run with it can name the skills it
can see and has no way to invoke one. A scenario that is not about skills keeps
it — that is what the flag was added for — and a scenario that needs the model
to reach for a skill passes skills_enabled=True to drop it.

Where it writes is not shared, though. A caller passes logs_root (and
lineage_root, if a test cares about parent resolution) and those become
CLAUDE_HARNESS_LOGS_ROOT / CLAUDE_HARNESS_LINEAGE_ROOT for the subprocess only —
the same two env vars logs_config.LogsConfig already reads for a hook that
cannot be
passed an argument. Omit them and the session falls back to the repo's real
database, which is what a manual `claude -p` run still does.

Every run costs tokens. Nothing here is imported by the logger's unit suite,
and pytest only reaches it from tests/, so the cost is paid when somebody runs
these tests on purpose.
"""

import json
import os
import subprocess

import project_paths  # noqa: F401  (puts logger/ on the path)

from logs_config import LINEAGE_ROOT_ENV as _LINEAGE_ROOT_ENV
from logs_config import LOGS_ROOT_ENV as _LOGS_ROOT_ENV

# A session that has not finished in this long is stuck, not slow. Well above
# what a one word reply takes, well below leaving a suite hanging for a person.
# A scenario that drives more than one turn — a spawn, and a spawn inside that
# spawn — passes its own, since for it this one would be the wrong measure.
RUN_TIMEOUT_SECONDS = 300

# The permission mode a driven session runs under by default. acceptEdits
# rather than bypassPermissions: most of these prompts ask for no tool at all,
# so the narrower mode is enough and a prompt cannot silently block the run.
PERMISSION_MODE = "acceptEdits"

# What a scenario passes instead when its prompt has to reach a shell command.
# acceptEdits covers file edits and nothing else, so a session asked to run git
# under it stops at a permission prompt it cannot answer — and a headless run
# denies rather than asking, which would look exactly like the guardrail
# refusing the call. See the guardrail scenarios in
# notes_integrity_guard_test.py, the only caller.
BYPASS_PERMISSIONS = "bypassPermissions"


def build_command(prompt, model, effort, skills_enabled=False,
                  permission_mode=PERMISSION_MODE):
    """The argument list, split out so a test can assert on it without spending tokens."""
    command = ["claude", "-p", prompt, "--model", model]
    if effort:
        command += ["--effort", effort]
    command += ["--output-format", "json",
                "--permission-mode", permission_mode,
                "--strict-mcp-config"]
    if not skills_enabled:
        command += ["--disable-slash-commands"]
    return command


def run(prompt, model="sonnet", effort="low", logs_root=None, lineage_root=None,
        skills_enabled=False, timeout=RUN_TIMEOUT_SECONDS,
        permission_mode=PERMISSION_MODE, extra_env=None):
    """One headless session. Returns (session id, the completed process).

    logs_root and lineage_root, when given, point the session's hooks at a
    database and a lineage store of the caller's choosing instead of the
    repo's real ones — see the module docstring. Both are plain paths; the env
    var names are an implementation detail of how a subprocess is told.

    skills_enabled says whether the session may load a skill — see the module
    docstring's note on --disable-slash-commands. Off by default, so a scenario
    that is not about skills keeps the stripped-down context.

    timeout is how long the session may take before it counts as stuck. The
    default suits a one word reply; a scenario driving a subagent, or a
    subagent of a subagent, is waiting on whole turns and says so itself.

    permission_mode is what the session may do without being asked. The default
    covers file edits; a scenario whose prompt has to reach a shell command
    passes BYPASS_PERMISSIONS instead.

    extra_env is anything else the session's own hooks read out of the
    environment, merged over the two roots above. logs_root and lineage_root
    have parameters of their own because every scenario isolates those; a
    variable only one scenario cares about goes here rather than growing this
    signature for each new hook.

    The session id is None when the run produced no parseable result object —
    a crash, a timeout kill, or a claude that printed something else. A caller
    treats that as a failed run rather than as a missing row, because without
    an id there is no way to tell which rows were this run's.
    """
    environment = dict(os.environ)
    if logs_root:
        environment[_LOGS_ROOT_ENV] = str(logs_root)
    if lineage_root:
        environment[_LINEAGE_ROOT_ENV] = str(lineage_root)
    for name, value in (extra_env or {}).items():
        environment[name] = str(value)

    completed = subprocess.run(
        build_command(prompt, model, effort, skills_enabled, permission_mode),
        cwd=project_paths.REPO_DIR, env=environment,
        capture_output=True, text=True, timeout=timeout)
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
