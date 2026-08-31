"""Which typed slash command is a skill being invoked, and what it is called.

A skill Claude picks for itself arrives as a `Skill` tool call, which
`PreToolUse` sees. A skill Kim types as `/greeting` never becomes a tool call
at all: Claude Code expands it and hands the body straight to the model, so the
only event that ever mentions it is `UserPromptSubmit`, whose payload carries
the prompt exactly as it was typed. That is why a slash-invoked skill needs a
second way in — see notes/features/hook/adrs/slashCommandIsSkill.md.

The whole difficulty is that `UserPromptSubmit` fires for every prompt, and a
prompt starting with a slash is as likely to be `/clear`, `/context` or
`/model` as it is to be a skill. Claude Code tells a hook nothing about which
of the two it is, and the built-in commands are neither enumerable from disk
nor stable across versions.

So a slash command counts as a skill only when a `SKILL.md` for that name is
found in one of the three places Claude Code loads skills from — the project's
own `.claude/skills/`, the personal `~/.claude/skills/`, and the plugin cache.
That answer is narrow on purpose, exactly the way file_read.is_read_like_bash
is: a skill this misses is one line absent from a log, while a `/clear` logged
as `Skill Triggered` is a line that lies. What it misses is the skills built
into the `claude` binary itself — `/code-review`, `/loop`, `/design` — which
ship inside a single compiled executable and leave nothing on disk to find.

The name is reported spelled the way it was typed, so a plugin skill keeps its
`plugin:skill` prefix and a directory-scoped one its `apps/web:` — the same
rule the `Skill` tool path follows. Only the lookup takes the part after the
last colon, because that is the directory the SKILL.md actually sits in.
"""

import glob
import os

# Where Claude Code loads skills from, as a SKILL.md path with one {} for the
# skill's directory name. The project root is not among them because it is not
# fixed: it comes from the payload, which names the directory the session is
# running in — a worktree has skills of its own, and they are the ones that
# session can invoke.
_PROJECT_SKILL = os.path.join("{}", ".claude", "skills", "{}", "SKILL.md")
_PERSONAL_SKILL = os.path.expanduser("~/.claude/skills/{}/SKILL.md")

# A plugin's own layout is not fixed either: the cache nests marketplace,
# plugin and version differently depending on where the plugin came from, so
# the depth above `skills/<name>/SKILL.md` is matched rather than assumed.
_PLUGIN_SKILL_GLOB = os.path.expanduser(
    "~/.claude/plugins/cache/*/*/*/skills/{}/SKILL.md")

_COMMAND_PREFIX = "/"

# What separates a plugin or a directory scope from the skill's own name:
# "i-have-adhd:i-have-adhd", "apps/web:deploy". Everything before the last one
# says where the skill came from, and only the part after it is a directory.
_SCOPE_SEPARATOR = ":"

# A name that is not a single directory is not a skill name. Nothing here would
# be found anyway, but a prompt that is a pasted absolute path should not send
# this looking up and down the filesystem to find that out.
_PATH_SEPARATORS = (os.sep, "/", "\\")
_RELATIVE_DIRECTORY_NAMES = (".", "..")


def resolve(prompt, project_dir=None):
    """The skill a typed prompt invokes, spelled as typed, or None.

    None covers every prompt that is not a slash command, and every slash
    command that no SKILL.md answers to — a built-in like `/context`, a
    mistyped skill name, or a prompt that merely opens with a path.

    project_dir is the directory the session is running in, off the payload.
    Omitted, only the personal and plugin locations are searched, which is the
    honest answer when nothing said where the project is.
    """
    name = _command_name(prompt)
    if name is None:
        return None
    return name if _skill_exists(_bare_name(name), project_dir) else None


def _command_name(prompt):
    """The command as typed without its slash, or None if this is not one.

    A slash command is the first thing on the line and takes its arguments
    after a space — `/todo logger some item` — so the first word is the whole
    of the name. A prompt that merely contains a slash somewhere is not one.
    """
    if not isinstance(prompt, str):
        return None
    if not prompt.startswith(_COMMAND_PREFIX):
        return None
    words = prompt.split()
    name = words[0][len(_COMMAND_PREFIX):] if words else ""
    return name or None


def _bare_name(name):
    """The skill's own directory name, without the plugin or scope in front."""
    return name.rsplit(_SCOPE_SEPARATOR, 1)[-1]


def _skill_exists(bare_name, project_dir):
    """Whether any of the three places Claude Code looks holds this skill.

    The name reaches the plugin lookup through glob.escape, because it is a
    word off a typed prompt and glob reads `*`, `?` and `[` as wildcards: `/*`
    would otherwise match the first plugin skill on disk and answer yes.
    """
    if not bare_name or bare_name in _RELATIVE_DIRECTORY_NAMES:
        return False
    if any(separator in bare_name for separator in _PATH_SEPARATORS):
        return False
    if project_dir and os.path.isfile(
            _PROJECT_SKILL.format(project_dir, bare_name)):
        return True
    if os.path.isfile(_PERSONAL_SKILL.format(bare_name)):
        return True
    return bool(glob.glob(_PLUGIN_SKILL_GLOB.format(glob.escape(bare_name))))
