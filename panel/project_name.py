"""What the `project` column holds: the project's directory name, then a slash
and the worktree's for a session or an agent inside one.

Read off the path alone, since the hook that writes it must never wait for
git; notes/features/telemetry/adrs/projectAboveSession.md.
"""

_SEPARATOR = "/"
_WORKTREES = "/.claude/worktrees/"


def of(cwd):
    """`<project>` or `<project>/<worktree>` for the directory `cwd`, or None
    when there is none or it names nothing."""
    if not isinstance(cwd, str):
        return None
    root, _, inside = cwd.partition(_WORKTREES)
    name = root.rstrip(_SEPARATOR).rpartition(_SEPARATOR)[2]
    if not name:
        return None
    entered = inside.rpartition(_WORKTREES)[2].partition(_SEPARATOR)[0]
    return name + _SEPARATOR + entered if entered else name


def base(project):
    """The project half of a stored `project`, whichever form it is in."""
    return project.partition(_SEPARATOR)[0]


def worktree(project):
    """The worktree half of a stored `project`, or None outside one."""
    return project.partition(_SEPARATOR)[2] or None
