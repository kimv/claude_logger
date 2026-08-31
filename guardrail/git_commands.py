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
    cd notes;git commit -m x            -> commit
    git -C /repo --no-pager rebase main -> rebase
    /usr/bin/git push                   -> push
    git commit -m "then git push"       -> commit, not push
    echo "git commit"                   -> nothing

`shlex` keeps a quoted argument as one token, so a subcommand named inside a
commit message or an `echo` is not mistaken for a command about to run — which
is exactly the case a regex over the raw string gets wrong. It reads
punctuation as punctuation, so an operator written without a space beside it
starts a fresh command rather than gluing onto the word before it; without
that, the `;` line above hands back `notes;git` and nothing matches.

What it does not see, and does not try to: a git alias (`git ci`), a command
built at runtime by another program (`python3 release.py`), a command inside a
quoted argument (`sh -c 'git commit'`), and anything inside a heredoc. The
third is the price of the quoting rule above rather than a separate oversight —
the token boundary that makes `-m "then git push"` safe is the one that hides
`-c 'git commit'`. A shell is not being emulated here; the question is only
whether the command as written names one of the six.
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

# The operators `_tokenize` hands back as tokens of their own. A token list is
# scanned for `git` from any position, so a fresh command after one of these is
# found without help; what the set is for is the other direction — stopping the
# search for a subcommand at the end of the command that named git.
_SEPARATORS = frozenset({"&&", "||", ";", "|", "&", "(", ")", "<", ">"})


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
    """The command as shell tokens, quotes honoured and operators standing alone.

    punctuation_chars is what puts a semicolon or a pipe in a token of its own
    instead of gluing it to the word beside it, so `cd notes;git commit` names
    git where a plain `shlex.split` hands back `notes;git` and nothing matches.
    The same argument is made at greater length in `logger/hook/bash_read.py`.
    `#` is left an ordinary character, because a subcommand reaching the scan
    from a place a real shell would ignore is the safe direction to be wrong
    in. A lexer that refuses the string — an unbalanced quote is the usual
    cause — falls back to a whitespace split for that same reason.
    """
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        return list(lexer)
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
