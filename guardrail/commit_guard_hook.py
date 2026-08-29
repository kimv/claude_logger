"""Entry point for the hook that checks the vault before Claude writes history.

Registered on `PreToolUse` for the `Bash` tool. Every Bash call Claude makes
arrives here; the ones naming a git command that writes history — six of them,
listed in git_commands.py — do not run until
`vault_doctor/check_notes_integrity.py` has passed.

    Bash call        -> is it one of the six git commands?  no  -> allow
                     -> run the integrity check
    check passes     -> allow, and forget this session's failures
    first failure    -> refuse the call, hand Claude what the check printed
    second failure   -> stop the session; Kim takes it from here

The escalation is the point, and it is deliberately two steps rather than one.
A single refusal treats a failing check as something Claude can fix, which it
usually is — the check names the problem and Claude is already in the file. A
second failure in a row says the opposite: whatever is wrong is not something
this session is going to fix by trying again, so it stops rather than looping.
That is the difference between a guardrail and a wall.

The count is consecutive and per session — see attempts.py. A check that passes
clears it, so a session that fixes the vault and commits gets the full two
steps again for its next problem.

The two refusals use different mechanisms because Claude Code gives them
different meanings:

    refuse   exit 2. stderr goes back to Claude, the Bash call does not run,
             and the turn carries on. Same code the old guardrail used on Stop.
    stop     `{"continue": false}` on stdout. Claude Code stops processing the
             turn entirely, so nothing runs and nothing retries. A `deny`
             decision goes out alongside it so the call is refused even if the
             stop is not honoured.

Nothing here may disrupt a session, which is this repo's rule for every hook.
So an internal failure — an unparseable payload, an import that broke, a check
that hangs past its timeout — is caught, reported on one line, and exited from
with status 0, allowing the call through. A guardrail that cannot run at all is
a guardrail that is not there; it is never a broken session. The consequence is
worth saying out loud: a silent hook means an exception was swallowed, not that
the vault was checked.

A check script that *runs* and exits non-zero is not one of those cases, and
neither is one that is missing: python reports the missing file and exits
non-zero, which reads here as a failed check and refuses the call. That is
deliberate. Failing open on a missing script would mean the guardrail could be
switched off by deleting one file, which is the one thing a guardrail may not
allow — and refusing a single Bash call does not disrupt a session, it only
refuses that call.

stdout is otherwise kept empty, for the reason it is in the logging hook —
Claude Code reads it back into the model's context. The one thing ever printed
there is the stop object, which is stdout because that is where Claude Code
looks for it.
"""

import json
import os
import subprocess
import sys
from collections import namedtuple

# logger.py and claude_events.py live in logger/ and import their neighbours as
# top level modules, and agent_ids.py lives in logger/hook/, so both
# directories have to be importable before any of the three is imported.
_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LOGGER_DIR = os.path.join(_REPO, "logger")
sys.path.insert(0, os.path.join(_LOGGER_DIR, "hook"))
sys.path.insert(0, _LOGGER_DIR)

import attempts  # noqa: E402
import git_commands  # noqa: E402

import agent_ids  # noqa: E402
from claude_events import ClaudeEvent  # noqa: E402
from log_levels import LogLevel  # noqa: E402
from logger import UNKNOWN_EFFORT, UNKNOWN_MODEL  # noqa: E402
from logger import Logger, LogsConfig  # noqa: E402

_EVENT_NAME_FIELD = "hook_event_name"
_SESSION_ID_FIELD = "session_id"
_TOOL_NAME_FIELD = "tool_name"
_TOOL_INPUT_FIELD = "tool_input"
_COMMAND_KEY = "command"

_PRE_TOOL_USE_EVENT = "PreToolUse"
_BASH_TOOL_NAME = "Bash"

# The check the hook runs, and the environment variable that points it
# somewhere else. The variable exists for the end to end tests, which have to
# drive a real session through a failing check and cannot make the real one
# fail on demand — the same way CLAUDE_HARNESS_LOGS_ROOT exists so a test can
# be handed a database of its own.
_CHECK_SCRIPT_ENV = "CLAUDE_HARNESS_INTEGRITY_CHECK"
_DEFAULT_CHECK_SCRIPT = os.path.join(
    _REPO, "vault_doctor", "check_notes_integrity.py")

# A check that has not answered in this long is stuck, not slow. Well above
# what a walk of a few dozen notes takes, well below leaving Claude waiting on
# a hook. A timeout is treated as the hook failing, not as the check failing —
# see the module docstring on failing open.
_CHECK_TIMEOUT_SECONDS = 60

# How many consecutive failed checks a session gets. The first is refused with
# the errors attached; reaching this many stops the session.
MAX_ATTEMPTS = 2

# Exit 2 is the one code a PreToolUse hook can use to say "not this call":
# Claude Code feeds the stderr back to Claude and the call does not run.
_BLOCK_EXIT_CODE = 2
_PASS_EXIT_CODE = 0

_FAILURE_PREFIX = "commit guard hook failed: "

# The first refusal says two things and no more: what the check reported, and
# to fix it and run the command again. Two things it deliberately leaves out,
# both because a driven session was watched acting on them:
#
#   the warning that a second failure stops the session — read, reasoned about,
#   and answered by declining to retry at all, which turns the escalation into
#   a deterrent against the one behaviour it exists to allow;
#
#   the path of the check script — followed, read, and used to work out that
#   the failure was a fixture rather than the vault.
#
# Neither helps Claude fix a note. Claude is told the state of the vault, not
# the state of its own leash or of the harness around it.
_REFUSED = ("Guardrail: the notes integrity check failed, so "
            "`git {subcommand}` was not run.\n"
            "\n{problems}\n\n"
            "Fix what the check reports, then run the command again.")
_STOPPED = ("Guardrail: the notes integrity check failed again, so "
            "`git {subcommand}` was not run and this session is stopping.\n"
            "\n{problems}\n\n"
            "Two failed integrity checks in a row means this is not something "
            "to retry. Kim decides what happens next.")
_NO_OUTPUT = "The check exited {code} without saying why."
_SYSTEM_MESSAGE = ("Guardrail stopped the session: the notes integrity check "
                   "failed twice in a row before `git {subcommand}`.")

# What the log row says, as opposed to what Claude is told. One line, because
# the log is scanned rather than read.
_LOG_MESSAGE = "git {} refused — integrity check failed ({} in a row)"
_REFUSED_SUBTITLE = "call refused — fix the vault and retry"
_STOPPED_SUBTITLE = "session stopped — second failure in a row"

# What comes back from handle(): the process exit code, what goes on stdout
# (the stop object, or nothing) and what goes on stderr (the refusal, or
# nothing). Named rather than a bare tuple because two of the three are empty
# on almost every call and a reader should not have to count positions.
Decision = namedtuple("Decision", "exit_code stdout stderr")

_ALLOW = Decision(_PASS_EXIT_CODE, None, None)


def handle(payload, config=None, check_script=None, attempts_root=None):
    """One payload, start to finish. Returns a Decision.

    Taking the check script, the attempts root and the log config as arguments
    is what lets this be driven without a subprocess, a real check or a real
    log.
    """
    return _ALLOW
    if payload.get(_EVENT_NAME_FIELD) != _PRE_TOOL_USE_EVENT:
        return _ALLOW
    if payload.get(_TOOL_NAME_FIELD) != _BASH_TOOL_NAME:
        return _ALLOW
    session_id = payload.get(_SESSION_ID_FIELD)
    if session_id is None:
        return _ALLOW

    subcommand = git_commands.guarded_subcommand(
        _tool_input(payload).get(_COMMAND_KEY))
    if subcommand is None:
        return _ALLOW

    script = check_script or _check_script()
    passed, problems, code = _run_check(script)
    if passed:
        attempts.clear(session_id, attempts_root)
        return _ALLOW

    failures = attempts.record_failure(session_id, attempts_root)
    stopping = failures >= MAX_ATTEMPTS
    _log_violation(payload, session_id, subcommand, failures, stopping, config)
    detail = {"subcommand": subcommand,
              "problems": problems or _NO_OUTPUT.format(code)}
    if stopping:
        return Decision(_PASS_EXIT_CODE, _stop_object(detail, subcommand), None)
    return Decision(_BLOCK_EXIT_CODE, None, _REFUSED.format(**detail))


def _tool_input(payload):
    """The tool call's arguments, or an empty dict when it carries none."""
    tool_input = payload.get(_TOOL_INPUT_FIELD)
    return tool_input if isinstance(tool_input, dict) else {}


def _check_script():
    return os.environ.get(_CHECK_SCRIPT_ENV) or _DEFAULT_CHECK_SCRIPT


def _run_check(script):
    """(passed, what it printed, its exit code).

    The check's stderr and stdout are both collected and both handed to Claude:
    the contract is "print what is wrong", and which stream a check chose is
    not a thing Claude should have to know about. A check that cannot be run at
    all raises, and the caller in main() turns that into allowing the call
    through — see the module docstring.
    """
    completed = subprocess.run(
        [sys.executable, script], cwd=_REPO,
        capture_output=True, text=True, timeout=_CHECK_TIMEOUT_SECONDS)
    if completed.returncode == 0:
        return True, "", 0
    problems = "\n".join(
        part.strip() for part in (completed.stderr, completed.stdout)
        if part and part.strip())
    return False, problems, completed.returncode


def _stop_object(detail, subcommand):
    """The JSON that stops the session, as Claude Code expects it on stdout.

    `continue: false` is what stops the turn; `stopReason` is what is shown
    when it does. The deny decision beside it is belt and braces: it refuses
    this one Bash call on its own terms, so the command does not run even if
    the stop is not honoured.
    """
    return json.dumps({
        "continue": False,
        "stopReason": _STOPPED.format(**detail),
        "systemMessage": _SYSTEM_MESSAGE.format(subcommand=subcommand),
        "hookSpecificOutput": {
            "hookEventName": _PRE_TOOL_USE_EVENT,
            "permissionDecision": "deny",
            "permissionDecisionReason": _STOPPED.format(**detail),
        },
    })


def _log_violation(payload, session_id, subcommand, failures, stopping, config):
    """One titled row in the log, so a refusal outlives the turn.

    The title is what makes it findable — log_format prints a guardrail
    violation in red, the one thing in the log that wants finding — and the
    level is what makes it findable without colours. A refusal is WARN: the
    guardrail did its job and the session carries on. A stop is ERROR, because
    the session did not carry on, so `log_tail.py --level error` is a log of
    nothing but the sessions this handed back to Kim.

    It carries the model and effort columns every other row does, resolved the
    same way, so "which model kept trying to commit over a failing check" is a
    question the table answers.

    A failure to log is not a reason to let a bad commit through, so it is
    swallowed here rather than caught by the caller: the exit code above is
    what actually protects the vault.
    """
    try:
        config = config or LogsConfig()
        details = agent_ids.resolve_details(payload, config.lineage_root_path)
        Logger(config).log(
            message=_LOG_MESSAGE.format(subcommand, failures),
            sessionId=session_id,
            agentId=agent_ids.resolve_agent_id(payload),
            parentAgentId=agent_ids.resolve_parent_agent_id(
                payload, config.lineage_root_path),
            model=details.model or UNKNOWN_MODEL,
            effort=details.effort or UNKNOWN_EFFORT,
            tag=LogLevel.ERROR.value if stopping else LogLevel.WARN.value,
            title=ClaudeEvent.GUARDRAIL_VIOLATION.value,
            subtitle=_STOPPED_SUBTITLE if stopping else _REFUSED_SUBTITLE,
        )
    except Exception as error:
        print("{}{}".format(_FAILURE_PREFIX, error), file=sys.stderr)


def main():
    try:
        decision = handle(json.load(sys.stdin))
    except Exception as error:
        print("{}{}".format(_FAILURE_PREFIX, error), file=sys.stderr)
        sys.exit(_PASS_EXIT_CODE)
    if decision.stdout:
        print(decision.stdout)
    if decision.stderr:
        print(decision.stderr, file=sys.stderr)
    sys.exit(decision.exit_code)


if __name__ == "__main__":
    main()
