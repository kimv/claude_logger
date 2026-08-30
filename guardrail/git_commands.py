"""Which shell commands are a git command that writes history.

The guardrail rides on `PreToolUse` for the `Bash` tool, so what it is handed
is a shell command as a string — not a parsed call naming a subcommand. This
module is the one place that turns that string into an answer to "is Claude
about to write history".

Six subcommands are guarded, and the set is the decision rather than an
implementation detail — see
notes/features/guardrail/adrs/guardedGitCommands.md. Five of them put commits
on a branch (`commit`, `merge`, `rebase`, `cherry-pick`, `revert`) and the sixth
publishes them (`push`). Commands that only move the working tree around —
`checkout`, `switch`, `stash`, `reset` — are deliberately not here: they change
what is on disk rather than what is recorded, and guarding them would stop a
session mid-navigation for no gain.

This is a heuristic over a shell command, in the same spirit as the logging
hook's `_is_read_like_bash`, and it is deliberately narrow in the same
direction: missing a guarded command is better than refusing an innocent one,
because a refusal costs a turn and a stopped session.

What it gets right, and why `shlex` rather than a regex:

    git commit -m "wip"                 -> commit
    cd notes && git merge topic         -> merge
    git -C /repo --no-pager rebase main -> rebase
    /usr/bin/git push                   -> push
    git commit -m "then git push"       -> commit, not push
    echo "git commit"                   -> nothing

`shlex` keeps a quoted argument as one token, so a subcommand named inside a
commit message or an `echo` is not mistaken for a command about to run — which
is exactly the case a regex over the raw string gets wrong.

What it does not see, and does not try to: a git alias (`git ci`), a command
built at runtime by another program (`python3 release.py`), and anything inside
a heredoc. A shell is not being emulated here; the question is only whether the
command as written names one of the six.
"""

import os
import shlex

# The six subcommands the hook guards. Five write commits onto a branch, the
# sixth publishes them. Every one of them makes the vault's current state part
# of the record, which is the moment the integrity check is worth paying for.
GUARDED_SUBCOMMANDS = frozenset({
    "commit", "merge", "rebase", "cherry-pick", "revert", "push",
})

# The program whose subcommand is being read.
_GIT = "git"

# git's own options, the ones that sit between `git` and the subcommand. Any
# token starting with "-" is skipped, which covers every `--option=value` form;
# these are the ones whose value is a separate token, so the token after them
# has to be skipped too or it reads as the subcommand.
_OPTIONS_TAKING_A_VALUE = frozenset({
    "-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path",
    "--super-prefix", "--config-env",
})

# Shell operators shlex hands back as ordinary tokens. A token list is scanned
# for `git` from any position, so these need no special handling — they are
# named only so `git` following one of them is understood to be a fresh
# command rather than an argument.
_SEPARATORS = frozenset({"&&", "||", ";", "|", "&", "\n"})


def guarded_subcommand(command):
    """The guarded git subcommand this shell command runs, or None.

    None means "nothing here writes history as far as this can tell", which is
    what lets the call through. A command running two guarded git commands
    reports the first: the hook refuses the whole Bash call either way, and the
    first is the one a reader of the refusal will look at.
    """
    if not isinstance(command, str) or not command.strip():
        return None
    for subcommand in _subcommands(_tokenize(command)):
        if subcommand in GUARDED_SUBCOMMANDS:
            return subcommand
    return None


def _tokenize(command):
    """The command as shell tokens, quotes honoured.

    An unbalanced quote makes `shlex` raise rather than guess. A whitespace
    split is the fallback: it over-reports — a subcommand inside a broken
    quote can reach the scan — and over-reporting is the safe direction for a
    string that is not a valid command in the first place.
    """
    try:
        return shlex.split(command, comments=False, posix=True)
    except ValueError:
        return command.split()


def _subcommands(tokens):
    """Every git subcommand named in this token list, in order.

    A token counts as git when its basename is `git`, so `/usr/bin/git` and a
    plain `git` are the same thing, and `sudo git commit` or `env X=1 git
    commit` are found without knowing what `sudo` and `env` are.
    """
    index = 0
    while index < len(tokens):
        if _is_git(tokens[index]):
            subcommand, index = _subcommand_after(tokens, index + 1)
            if subcommand is not None:
                yield subcommand
                continue
        index += 1


def _is_git(token):
    return os.path.basename(token) == _GIT


def _subcommand_after(tokens, index):
    """The first bare token after git's own options, and where scanning resumes.

    (None, index) when the command ends, or hits a separator, before naming a
    subcommand — `git --version`, or a bare `git`.
    """
    while index < len(tokens):
        token = tokens[index]
        if token in _SEPARATORS:
            return None, index
        if token.startswith("-"):
            index += 2 if token in _OPTIONS_TAKING_A_VALUE else 1
            continue
        return token, index + 1
    return None, index
