#!/usr/bin/env python3
# SessionStart hook: injects one or more skills' rulesets into context on
# every session for this project, so they apply without the user typing
# /<skill> first. Looks first for a plugin skill, then a project skill under
# this repo's .claude/skills/. Frontmatter-stripping logic mirrors the
# i-have-adhd plugin's own reference hook (hooks/always-on.sh).
# Skill names to load are passed as argv, e.g. `... adhd-mode-session-start.py
# i-have-adhd`. Never blocks session start: any failure exits 0 with no output.
#
# Every skill it actually loads also gets a `Skill Triggered` row of its own,
# the same title the Skill tool and a typed slash command write. This script is
# the only thing that can write those rows: a loaded skill reaches the model
# through this one's stdout, so no tool call and no prompt ever names it and
# logger/hook/claude_hook.py has nothing to see. See
# notes/features/hook/adrs/A loaded skill is logged by the loader.md.
#
# stdout here is the ruleset itself, which Claude Code reads back into the
# model's context, so unlike the logging hook nothing else may ever be printed
# on it. A failure goes to stderr instead, the way guardrail's does.

import glob
import json
import os
import sys

# The repo root, above .claude/hooks/, and the directory holding the logger.
# logger.py and claude_events.py import their neighbours as top level modules
# and agent_ids.py lives in logger/hook/, so both directories have to be
# importable before any of the three is — done in _log_loaded, not here.
_REPO = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_LOGGER_DIR = os.path.join(_REPO, "logger")

_SESSION_ID_FIELD = "session_id"

# Said above a loaded skill's line, because the message alone reads exactly
# like a skill Claude chose for itself. This is the one road where nobody
# asked: the ruleset is in context because the settings say so.
_LOADED_SUBTITLE = "auto-loaded at session start — not invoked"

_FAILURE_PREFIX = "skill loader hook logging failed: "


def strip_frontmatter(text):
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].rstrip("\n") != "---":
        return text
    for i in range(1, len(lines)):
        if lines[i].rstrip("\n") == "---":
            return "".join(lines[i + 1:])
    return text


def find_plugin_skill_path(name):
    plugin_roots = sorted(
        glob.glob(os.path.expanduser(f"~/.claude/plugins/cache/{name}/{name}/*/"))
    )
    if not plugin_roots:
        return None
    skill_path = os.path.join(plugin_roots[-1], "skills", name, "SKILL.md")
    return skill_path if os.path.isfile(skill_path) else None


def find_project_skill_path(name):
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    skill_path = os.path.join(project_root, "skills", name, "SKILL.md")
    return skill_path if os.path.isfile(skill_path) else None


def find_skill_path(name):
    return find_plugin_skill_path(name) or find_project_skill_path(name)


def load_skill(name):
    skill_path = find_skill_path(name)
    if skill_path is None:
        return None

    with open(skill_path, "r") as f:
        text = f.read()

    body = strip_frontmatter(text).rstrip("\n")

    return (
        f'{name.upper()} MODE ACTIVE for this project (auto-loaded by '
        '.claude/settings.local.json SessionStart hook, not a manual '
        f'/{name} invocation). The ruleset below applies to every response '
        'for the rest of the session.\n\n' + body + '\n'
    )


def read_payload(stream=None):
    """The SessionStart event Claude Code wrote to stdin, or an empty dict.

    Nothing about printing a ruleset needs it, so a hook run by hand reads as
    an empty payload rather than blocking on a read that will never come: a
    terminal on stdin is not an event, and neither is anything that does not
    parse. What that costs is the log rows, which _log_loaded declines to write
    without a session to hang them on.
    """
    stream = sys.stdin if stream is None else stream
    try:
        if stream is None or stream.isatty():
            return {}
        return json.loads(stream.read() or "{}")
    except Exception:
        return {}


def _log_loaded(names, payload):
    """One `Skill Triggered` row per skill whose ruleset reached the context.

    A skill that was asked for and not found on disk writes no row: nothing
    entered the context, and a line saying otherwise would be a line that lies
    — the same rule skill_command.py follows for a typed slash command. A
    payload naming no session writes none either, because a row with no session
    belongs to nothing.

    The logger is imported here rather than at the top of the file. Printing
    the rulesets is this hook's job and logging them is only its record, so an
    import that fails — a missing logger/, a broken module — has to cost the
    rows and not the ruleset; at the top of the file it would cost both.

    Model and effort are resolved the way every other row's are, and at session
    start neither is knowable: this fires before the first turn has been
    written, so both read as their markers. That is by construction and is
    catalogued in notes/Unknown log values.md.

    The session's name is resolved and marked the same way, and for the same
    reason reads as its marker here: Claude Code writes the generated title a
    turn or two in. The agent's name takes no marker at all. This is a
    SessionStart hook, so it only ever fires on the main thread, and a main
    thread with no name has none rather than an unobserved one — see
    notes/features/logger/adrs/Session and agent names as columns.md.
    """
    session_id = payload.get(_SESSION_ID_FIELD)
    if not names or not session_id:
        return
    try:
        sys.path.insert(0, os.path.join(_LOGGER_DIR, "hook"))
        sys.path.insert(0, _LOGGER_DIR)

        import agent_ids
        from claude_events import ClaudeEvent
        from logger import UNKNOWN_EFFORT, UNKNOWN_MODEL
        from logger import UNKNOWN_SESSION_NAME
        from logger import Logger, LogsConfig

        config = LogsConfig()
        details = agent_ids.resolve_details(payload, config.lineage_root_path)
        logger = Logger(config)
        for name in names:
            logger.log(
                message=name,
                sessionId=session_id,
                sessionName=agent_ids.resolve_session_name(payload)
                or UNKNOWN_SESSION_NAME,
                agentId=agent_ids.resolve_agent_id(payload),
                agentName=details.name,
                parentAgentId=agent_ids.resolve_parent_agent_id(
                    payload, config.lineage_root_path),
                model=details.model or UNKNOWN_MODEL,
                effort=details.effort or UNKNOWN_EFFORT,
                title=ClaudeEvent.SKILL_TRIGGERED.value,
                subtitle=_LOADED_SUBTITLE,
            )
    except Exception as error:
        print("{}{}".format(_FAILURE_PREFIX, error), file=sys.stderr)


def main(skill_names, payload=None):
    """Every named skill's ruleset on stdout, then a row for each that loaded.

    In that order, because the rulesets are what the session is waiting on: a
    log write that is slow, or that raises on its way to being caught, must not
    come between the model and the rules it is meant to be following.
    """
    payload = read_payload() if payload is None else payload
    loaded = [(name, load_skill(name)) for name in skill_names]
    sys.stdout.write('\n'.join(block for _, block in loaded if block))
    _log_loaded([name for name, block in loaded if block], payload)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception:
        pass
    sys.exit(0)
