"""Which typed slash command is a skill being invoked, and what it is called.

A slash command counts as a skill only when a SKILL.md answers to its name in
the project, personal or plugin skill location; a built-in resolves to None.
Rationale: notes/features/hook/adrs/slashCommandIsSkill.md.
"""

import glob
import os

_PROJECT_SKILL = os.path.join("{}", ".claude", "skills", "{}", "SKILL.md")
_PERSONAL_SKILL = os.path.expanduser("~/.claude/skills/{}/SKILL.md")
_PLUGIN_SKILL_GLOB = os.path.expanduser(
    "~/.claude/plugins/cache/*/*/*/skills/**/{}/SKILL.md")

_COMMAND_PREFIX = "/"
_SCOPE_SEPARATOR = ":"
_PATH_SEPARATORS = (os.sep, "/", "\\")
_RELATIVE_DIRECTORY_NAMES = (".", "..")


def resolve(prompt, project_dir=None):
    """The skill a typed prompt invokes, spelled as typed, or None.

    None covers every prompt that is not a slash command, and every slash
    command that no SKILL.md answers to — a built-in like `/context`, a
    mistyped skill name, or a prompt that merely opens with a path.
    project_dir is the directory the session is running in, off the payload;
    omitted, only the personal and plugin locations are searched.
    """
    name = _command_name(prompt)
    if name is None:
        return None
    return name if _skill_exists(_bare_name(name), project_dir) else None


def _command_name(prompt):
    """The command as typed without its slash, or None if this is not one.

    A slash command is the first thing on the line and takes its arguments
    after a space, so the first word is the whole of the name. A prompt that
    merely contains a slash somewhere is not one.
    """
    if not isinstance(prompt, str):
        return None
    if not prompt.startswith(_COMMAND_PREFIX):
        return None
    words = prompt.split()
    name = words[0][len(_COMMAND_PREFIX):] if words else ""
    return name or None


def _bare_name(name):
    """The skill's own directory name, without the plugin or scope in front.

    A plugin skill keeps its `plugin:skill` spelling in the report; only the
    lookup takes the part after the last colon, the directory it sits in.
    """
    return name.rsplit(_SCOPE_SEPARATOR, 1)[-1]


def _skill_exists(bare_name, project_dir):
    """Whether any of the three places Claude Code looks holds this skill.

    The plugin cache nests marketplace, plugin and version unevenly, and a
    plugin may file a skill under a category directory of its own, so the
    depth is matched by a recursive glob. The name reaches it through glob.escape,
    since it is a word off a typed prompt and `/*` would otherwise match the
    first plugin skill on disk. A name holding a path separator is refused
    without touching the disk at all.
    """
    if not bare_name or bare_name in _RELATIVE_DIRECTORY_NAMES:
        return False
    if any(separator in bare_name for separator in _PATH_SEPARATORS):
        return False
    if _in_a_project(bare_name, project_dir):
        return True
    if os.path.isfile(_PERSONAL_SKILL.format(bare_name)):
        return True
    return bool(glob.glob(_PLUGIN_SKILL_GLOB.format(glob.escape(bare_name)),
                          recursive=True))


def _in_a_project(bare_name, project_dir):
    """Whether the session's directory or any above it holds this skill: the
    payload names where the session is working, which need not be the root
    its `.claude` sits in."""
    if not project_dir:
        return False
    directory = os.path.abspath(project_dir)
    while True:
        if os.path.isfile(_PROJECT_SKILL.format(directory, bare_name)):
            return True
        parent = os.path.dirname(directory)
        if parent == directory:
            return False
        directory = parent
