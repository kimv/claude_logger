#!/usr/bin/env python3
"""SessionStart and SubagentStart hook: puts the named skills' rulesets into
every agent's context, the main thread's and each subagent's.

Each name on argv, e.g. `... skill-loader.py <skill>`, is looked up first as a
plugin skill, then as a project skill under this repo's .claude/skills/, so it
applies without the user typing /<skill> first. Wired by a SessionStart and a
SubagentStart entry in .claude/settings.json. Never blocks an agent's start:
any failure exits 0 with no output.

Every skill it actually loads also gets a skill events row of its own, the
same row the Skill tool and a typed slash command write. This script is the
only thing that can write those rows: a loaded skill reaches the model through
this one's stdout, so no tool call and no prompt ever names it and
panel/hook/claude_hook.py has nothing to see. See
notes/features/hook/adrs/loaderLogsSkill.md.

stdout here is the ruleset itself, which Claude Code reads back into the
model's context: as plain text at SessionStart, and wrapped as
`additionalContext` at SubagentStart, the only form that event reads. So unlike
the logging hook nothing else may ever be printed on it. A failure goes to
stderr instead.
"""

import glob
import json
import os
import sys

_REPO = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_FAILURE_PREFIX = "skill loader hook logging failed: "

_SESSION_START_EVENT = "SessionStart"
_SUBAGENT_START_EVENT = "SubagentStart"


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


def load_skill(name, event=_SESSION_START_EVENT):
    """The skill's ruleset under a header naming the hook that loaded it, or
    None when no SKILL.md answers to the name."""
    skill_path = find_skill_path(name)
    if skill_path is None:
        return None

    with open(skill_path, "r") as f:
        text = f.read()

    body = strip_frontmatter(text).rstrip("\n")

    return (
        f'{name.upper()} MODE ACTIVE for this project (auto-loaded by '
        f'.claude/settings.json {event} hook, not a manual '
        f'/{name} invocation). The ruleset below applies to every response '
        'for the rest of the session.\n\n' + body + '\n'
    )


def event_name(payload):
    """The event this run answers, SessionStart when the payload names none:
    a run by hand prints what a session start would."""
    if isinstance(payload, dict) and payload.get("hook_event_name"):
        return payload["hook_event_name"]
    return _SESSION_START_EVENT


def render(event, rulesets):
    """stdout for this event: SessionStart reads plain text into the context,
    SubagentStart only JSON's `additionalContext`, and nothing loaded is
    nothing printed either way."""
    if event != _SUBAGENT_START_EVENT or not rulesets:
        return rulesets
    return json.dumps({"hookSpecificOutput": {
        "hookEventName": event, "additionalContext": rulesets}})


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
    """One skill events row per skill whose ruleset reached the context.

    A skill that was asked for and not found on disk writes no row: nothing
    entered the context, and a line saying otherwise would be a line that lies
    — the same rule skill_command.py follows for a typed slash command. A
    payload naming no session writes none either, because a row with no session
    belongs to nothing; log_skill holds that guard.

    The panel package is imported here rather than at the top of the file.
    Printing the rulesets is this hook's job and logging them is only its
    record, so an import that fails — a missing panel/, a broken module — has
    to cost the rows and not the ruleset; at the top of the file it would cost
    both.

    Every column is resolved the way every other row's are, and at an agent's
    start most are not knowable yet: no turn has been written, so model and
    effort read as their markers, and so does a subagent's parent when this
    row lands before the logging hook's own SubagentStart has claimed its
    spawn. That is by construction and is catalogued in
    notes/unknownLogValues.md.
    """
    if not names:
        return
    try:
        if _REPO not in sys.path:
            sys.path.insert(0, _REPO)

        from panel.hook import claude_hook

        for name in names:
            claude_hook.log_skill(payload, name)
    except Exception as error:
        print("{}{}".format(_FAILURE_PREFIX, error), file=sys.stderr)


def main(skill_names, payload=None):
    """Every named skill's ruleset on stdout, then a row for each that loaded.

    In that order, because the rulesets are what the session is waiting on: a
    log write that is slow, or that raises on its way to being caught, must not
    come between the model and the rules it is meant to be following.
    """
    payload = read_payload() if payload is None else payload
    event = event_name(payload)
    loaded = [(name, load_skill(name, event)) for name in skill_names]
    rulesets = '\n'.join(block for _, block in loaded if block)
    sys.stdout.write(render(event, rulesets))
    _log_loaded([name for name, block in loaded if block], payload)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception:
        pass
    sys.exit(0)
