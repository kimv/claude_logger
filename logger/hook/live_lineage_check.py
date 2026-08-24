"""Drives real Claude Code sessions and checks the parent each line reports.

Deliberately not named *_test.py, so pytest never picks it up: every run starts
real sessions and spends real tokens. Run it by hand when the lineage code
changes, and read the table it prints.

    python3 logger/hook/live_lineage_check.py --model sonnet --model haiku

The unit suite proves the resolver against payloads this project wrote. Only a
real session proves the wiring: that Claude Code fires PreToolUse on the Agent
tool, that SubagentStart arrives after it, and that the ids in those payloads
line up the way the resolver assumes. Each case builds a throwaway project
directory with its own .claude/settings.json pointing at the real
claude_hook.py, and its own log and lineage roots handed over in
CLAUDE_HARNESS_LOGS_ROOT and CLAUDE_HARNESS_LINEAGE_ROOT, so nothing here
writes where a live session would.

Four shapes, each run on every model asked for, as both the driving model and
the model argument handed to the Agent tool. Opus is excluded: nothing here
needs it and it is the expensive one.

    D0     no subagents      the session line is the main agent, parent null
    D1     main -> A         every line of A names the main agent
    D2     main -> A -> B    B names A, and A names the main agent
    D1x3   main -> A, B, C   all three name the main agent, none borrows
                             another's spawn

The prompts spell out the exact tool calls, because a weaker driving model may
simply not spawn anything. A run that never spawned is reported as DID NOT
SPAWN, which is a prompting failure and not a lineage failure, and is kept
distinct from a resolved parent that is wrong.

Each run leaves the sessions it started under ~/.claude/projects, in a
directory named after the throwaway project. They are small and harmless, but
they are not cleaned up here.

Claude Code writes a sidecar of its own beside each subagent transcript,
agent-<id>.meta.json, holding parentAgentId and spawnDepth. Production code
never opens it — that is the whole point of the lineage map. Here it is read as
an independent oracle: if it disagrees with what was logged, the disagreement
is printed. A missing sidecar is not a failure, since most subagents never get
one, which is why it was dropped as a source.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import namedtuple

_HOOK_PATH = os.path.abspath(__file__).replace(
    "live_lineage_check.py", "claude_hook.py")

MAIN_AGENT = "---MAIN AGENT---"
UNKNOWN_PARENT = "UNKNOWN_PARENT_AGENT_ID"
NO_PARENT = "null"
DEFAULT_MODELS = ("sonnet", "haiku")
RUN_TIMEOUT_SECONDS = 600

_ANSI = re.compile(r"\033\[[0-9;]*m")
_MESSAGE_LINE = re.compile(
    r"^\d{2}[A-Za-z]{3}\d{2}-[\d:]+ \| (?P<session>[^|]*) \| "
    r"(?P<agent>[^|]*) \| (?P<parent>[^:]*): \S+ -> ")
_DASHES = re.compile(r"^-+$")
_SUBTITLE = re.compile(r"^\+\+\+ .* \+\+\+$")

Entry = namedtuple("Entry", "title session agent parent")
Outcome = namedtuple("Outcome", "case model verdict detail")

PASSED = "PASS"
FAILED = "FAIL"
DID_NOT_SPAWN = "DID NOT SPAWN"
NO_LINES = "NO LINES LOGGED"


# --- The prompts ----------------------------------------------------------

def spawn_instruction(model, prompt):
    """One Agent call, spelled out so a weaker driving model still makes it."""
    return ("Call the Agent tool exactly once, with subagent_type "
            "'general-purpose', model '{}', and this prompt: \"{}\". "
            "Do not use any other tool.".format(model, prompt))


def case_prompt(case, model):
    if case == "D0":
        return "Reply with the single word: done. Do not use any tool."
    if case == "D1":
        return spawn_instruction(model, "Reply with the single word: ok.")
    if case == "D2":
        return spawn_instruction(model, spawn_instruction(
            model, "Reply with the single word: ok.").replace('"', "'"))
    return ("Call the Agent tool exactly three times, all three calls in one "
            "message so they run at the same time. Each call uses "
            "subagent_type 'general-purpose', model '{}', and the prompt "
            "\"Reply with the single word: ok.\". Do not use any other "
            "tool.".format(model))


# --- Running one case -----------------------------------------------------

def write_settings(project_dir):
    """The same five registrations as .claude/settings.local.json in this repo."""
    command = {"type": "command",
               "command": 'python3 "{}"'.format(_HOOK_PATH),
               "timeout": 10}
    settings = {"hooks": {
        "SessionStart": [{"hooks": [dict(command)]}],
        "SubagentStart": [{"hooks": [dict(command)]}],
        "SubagentStop": [{"hooks": [dict(command)]}],
        "PreToolUse": [{"matcher": "Skill", "hooks": [dict(command)]},
                       {"matcher": "Agent", "hooks": [dict(command)]}],
        "PostToolUse": [{"matcher": "Agent", "hooks": [dict(command)]}],
    }}
    claude_dir = os.path.join(project_dir, ".claude")
    os.makedirs(claude_dir, exist_ok=True)
    with open(os.path.join(claude_dir, "settings.json"), "w") as settings_file:
        json.dump(settings, settings_file, indent=2)


def run_claude(project_dir, prompt, model):
    """One headless session. Returns its session id and the raw result."""
    environment = dict(os.environ)
    environment["CLAUDE_HARNESS_LOGS_ROOT"] = os.path.join(
        project_dir, "logs")
    environment["CLAUDE_HARNESS_LINEAGE_ROOT"] = os.path.join(
        project_dir, "lineage")

    completed = subprocess.run(
        ["claude", "-p", prompt, "--model", model,
         "--output-format", "json", "--permission-mode", "acceptEdits"],
        cwd=project_dir, env=environment, capture_output=True, text=True,
        timeout=RUN_TIMEOUT_SECONDS)

    session_id = None
    try:
        session_id = json.loads(completed.stdout).get("session_id")
    except Exception:
        pass
    return session_id, completed


def read_entries(project_dir):
    """Every logged entry, as (title, session, agent, parent)."""
    logs_root = os.path.join(project_dir, "logs")
    if not os.path.isdir(logs_root):
        return []

    lines = []
    for name in sorted(os.listdir(logs_root)):
        with open(os.path.join(logs_root, name)) as log_file:
            lines.extend(log_file.read().splitlines())

    entries = []
    title = None
    for line in lines:
        plain = _ANSI.sub("", line)
        if not plain or _DASHES.match(plain) or _SUBTITLE.match(plain):
            continue
        match = _MESSAGE_LINE.match(plain)
        if match is None:
            title = plain
            continue
        entries.append(Entry(title=title,
                             session=match.group("session"),
                             agent=match.group("agent"),
                             parent=match.group("parent")))
    return entries


# --- What each case expects -----------------------------------------------

def subagent_entries(entries):
    return [entry for entry in entries if entry.agent != MAIN_AGENT]


def parents_by_agent(entries):
    """Every parent each subagent was logged with, so a change is visible."""
    seen = {}
    for entry in subagent_entries(entries):
        seen.setdefault(entry.agent, []).append(entry.parent)
    return seen


def check_no_subagents(entries):
    main_entries = [entry for entry in entries if entry.agent == MAIN_AGENT]
    if not main_entries:
        return FAILED, "no main thread line was logged"
    wrong = [entry for entry in main_entries if entry.parent != NO_PARENT]
    if wrong:
        return FAILED, "main thread parent was {}".format(wrong[0].parent)
    if subagent_entries(entries):
        return FAILED, "a subagent logged in a case that spawns none"
    return PASSED, "{} main thread lines, all parent null".format(
        len(main_entries))


def check_one_subagent(entries):
    parents = parents_by_agent(entries)
    if not parents:
        return DID_NOT_SPAWN, "no subagent line was logged"
    wrong = {agent: seen for agent, seen in parents.items()
             if set(seen) != {MAIN_AGENT}}
    if wrong:
        return FAILED, "expected only {}, got {}".format(MAIN_AGENT, wrong)
    return PASSED, "{} named {} on every line".format(
        ", ".join(sorted(parents)), MAIN_AGENT)


def check_nested_subagents(entries):
    parents = parents_by_agent(entries)
    if len(parents) < 2:
        return DID_NOT_SPAWN, "{} subagent(s) logged, needed 2".format(
            len(parents))

    children_of_main = [agent for agent, seen in parents.items()
                        if set(seen) == {MAIN_AGENT}]
    if len(children_of_main) != 1:
        return FAILED, "expected one child of the main thread, got {}".format(
            children_of_main or "none")

    spawner = children_of_main[0]
    grandchildren = [agent for agent, seen in parents.items()
                     if set(seen) == {spawner}]
    if not grandchildren:
        return FAILED, "no subagent named {} as its parent; got {}".format(
            spawner, parents)
    return PASSED, "{} named {}, which named {}".format(
        grandchildren[0], spawner, MAIN_AGENT)


def check_three_subagents(entries):
    parents = parents_by_agent(entries)
    if len(parents) < 3:
        return DID_NOT_SPAWN, "{} subagent(s) logged, needed 3".format(
            len(parents))
    wrong = {agent: seen for agent, seen in parents.items()
             if set(seen) != {MAIN_AGENT}}
    if wrong:
        return FAILED, "expected only {}, got {}".format(MAIN_AGENT, wrong)
    return PASSED, "{} distinct subagents, all naming {}".format(
        len(parents), MAIN_AGENT)


CHECKS = {
    "D0": check_no_subagents,
    "D1": check_one_subagent,
    "D2": check_nested_subagents,
    "D1x3": check_three_subagents,
}


# --- Claude Code's own sidecars, as an independent oracle -----------------

def sidecar_parents(project_dir, session_id):
    """{agent id: parent} from Claude Code's own files, for what has them.

    Test only. Production never opens these, which is what the lineage map
    exists to avoid; here they are a second opinion on the same question.
    """
    if not session_id:
        return {}
    encoded = re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(project_dir))
    subagents = os.path.expanduser(os.path.join(
        "~/.claude/projects", encoded, session_id, "subagents"))
    if not os.path.isdir(subagents):
        return {}

    found = {}
    for name in os.listdir(subagents):
        if not name.endswith(".meta.json"):
            continue
        agent_id = name[len("agent-"):-len(".meta.json")]
        try:
            with open(os.path.join(subagents, name)) as sidecar:
                meta = json.load(sidecar)
        except Exception:
            continue
        found[agent_id] = (meta.get("parentAgentId")
                           or (MAIN_AGENT if meta.get("spawnDepth") == 1
                               else None))
    return found


def oracle_disagreements(entries, oracle):
    """Where the sidecar and the log name different parents for one agent."""
    disagreements = []
    for agent, parents in parents_by_agent(entries).items():
        expected = oracle.get(agent)
        if expected is None:
            continue
        for parent in set(parents):
            if parent != expected:
                disagreements.append(
                    "{}: logged {}, sidecar says {}".format(
                        agent, parent, expected))
    return disagreements


# --- Driving the whole thing ----------------------------------------------

def run_case(case, model, workspace):
    project_dir = os.path.join(workspace, "{}-{}".format(case, model))
    os.makedirs(project_dir, exist_ok=True)
    write_settings(project_dir)

    session_id, completed = run_claude(project_dir, case_prompt(case, model),
                                       model)
    entries = read_entries(project_dir)
    if not entries:
        detail = "claude exited {}".format(completed.returncode)
        if completed.stderr.strip():
            detail += "; stderr: {}".format(completed.stderr.strip()[:200])
        return Outcome(case, model, NO_LINES, detail)

    verdict, detail = CHECKS[case](entries)
    disagreements = oracle_disagreements(
        entries, sidecar_parents(project_dir, session_id))
    if disagreements:
        verdict = FAILED
        detail = "{}; sidecar disagrees: {}".format(
            detail, "; ".join(disagreements))
    return Outcome(case, model, verdict, detail)


def report(outcomes):
    width = max(len(outcome.verdict) for outcome in outcomes)
    print()
    for outcome in outcomes:
        print("{:<5} {:<7} {:<{width}}  {}".format(
            outcome.case, outcome.model, outcome.verdict, outcome.detail,
            width=width))
    failures = [outcome for outcome in outcomes
                if outcome.verdict != PASSED]
    print()
    print("{} of {} passed".format(
        len(outcomes) - len(failures), len(outcomes)))
    return 1 if failures else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", action="append", dest="models",
                        help="repeatable; defaults to sonnet and haiku")
    parser.add_argument("--case", action="append", dest="cases",
                        choices=sorted(CHECKS),
                        help="repeatable; defaults to all four")
    parser.add_argument("--keep", action="store_true",
                        help="leave the throwaway project dirs in place")
    arguments = parser.parse_args()

    models = arguments.models or list(DEFAULT_MODELS)
    cases = arguments.cases or ["D0", "D1", "D2", "D1x3"]
    if shutil.which("claude") is None:
        print("claude is not on PATH; nothing to drive")
        return 1

    workspace = tempfile.mkdtemp(prefix="live-lineage-")
    print("workspace: {}".format(workspace))
    outcomes = []
    try:
        for model in models:
            for case in cases:
                print("running {} on {} ...".format(case, model))
                outcomes.append(run_case(case, model, workspace))
    finally:
        if not arguments.keep:
            shutil.rmtree(workspace, ignore_errors=True)
    return report(outcomes)


if __name__ == "__main__":
    sys.exit(main())
