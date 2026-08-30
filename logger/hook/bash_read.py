"""What a shell command read, in the order the shell would have run it.

This is the syntax half of a Bash read. It tokenises the command the way a
shell would, finds the words that print a file rather than change one, and
names both the arguments each of those words was given and the window it asked
for. It never touches the disk: which of those arguments is a real file is
`file_read`'s question, asked against a payload this module has never seen.

Splitting it that way round is the point. The two halves used to be one loop,
and a loop that parses and stats at the same time is one careless edit away
from letting an early `head -5` in a pipeline answer for the `cat` further
along that actually named the file. Here the parser offers candidates in
command order and each candidate carries the word it came from, so the window
belongs to whichever word won rather than to the first one tried.

Everything about the reading is deliberately cautious. A flag is skipped, a
command's arguments end at the first pipe, semicolon or ampersand so one
command's never answer for another's, and a token is offered rather than
claimed — a name that is nothing on disk is passed over by the half that can
tell. What this cannot see, it does not guess at: a read hidden inside another
program is invisible here the same way it is to a person skimming the command.
"""

import os
import re
import shlex
from collections import namedtuple

from read_window import ReadWindow, line_number

# The first word of a command that identifies it as a read rather than a write:
# cat, grep and their kin print a file's contents without changing it, which is
# the same thing Read, Grep and Glob do directly. Deliberately narrow —
# mislabelling a write as a read would be worse than missing a read this cannot
# see.
READ_LIKE_COMMANDS = frozenset({
    "cat", "head", "tail", "less", "more", "grep", "egrep", "fgrep", "rg",
    "ag", "sed", "awk", "wc", "strings", "xxd", "hexdump", "od", "file",
})

# Where one command in a shell line ends and the next begins.
_COMMAND_SEPARATORS = frozenset({
    "|", "||", "&", "&&", ";", ";;", "(", ")", "<", ">", ">>", "<<",
})

# The cheap tokeniser used when the shell lexer refuses the command outright,
# which an unbalanced quote will do. It splits on whitespace and on the
# separators above, which is enough for a read-like word and its arguments.
_ROUGH_TOKEN_SPLIT = re.compile(r"[\s|;&()<>]+")

# The words that read part of a file, and how the part is named. head and tail
# take a count and default to ten when given none; sed takes a range and is
# only partial when it was given one, since a bare `sed` streams the lot. A
# grep of any kind prints what matched and nothing else, so it is partial by
# construction with no window to name.
_HEAD_WORDS = frozenset({"head"})
_TAIL_WORDS = frozenset({"tail"})
_SED_WORDS = frozenset({"sed"})
_GREP_WORDS = frozenset({"grep", "egrep", "fgrep", "rg", "ag"})
_DEFAULT_HEAD_TAIL_LINES = 10

# `-n 20` and `-20` both mean twenty lines to head and tail.
_COUNT_FLAG = "-n"
_SHORT_COUNT = re.compile(r"^-(\d+)$")

# A sed script that selects a range of lines and prints it: `1,50p`, `40p`, and
# the same with the addresses quoted, which shlex has already unwrapped.
_SED_RANGE = re.compile(r"^(\d+)(?:,(\d+))?p$")

Candidate = namedtuple("Candidate", "argument word")


class BashRead:
    """One shell command: what it may have read, and how much of each file."""

    def __init__(self, command):
        """The command split the way a shell would split it."""
        self.tokens = _tokens(command)

    def is_read_like(self):
        """Whether a word in the command reads a file rather than writes one."""
        return any(_is_read_like(token) for token in self.tokens)

    def candidates(self):
        """Every argument of every read-like word, in command order.

        Each carries the word it belongs to, which is what `window` needs and
        what stops the answer being read off the wrong command.
        """
        for index, token in enumerate(self.tokens):
            if _is_read_like(token):
                for argument in self.arguments_after(index):
                    yield Candidate(argument=argument, word=index)

    def window(self, word):
        """The part of the file the read-like word at `word` asked for, or None.

        None is the whole file, which is what a bare `cat` reads and what a
        `sed` given no print script streams past.
        """
        name = os.path.basename(self.tokens[word])
        span = self.own_tokens(word)
        if name in _GREP_WORDS:
            return ReadWindow.matching_lines()
        if name in _HEAD_WORDS:
            return ReadWindow.first_lines(_line_count(span))
        if name in _TAIL_WORDS:
            return ReadWindow.last_lines(_line_count(span))
        if name in _SED_WORDS:
            return _sed_range(span)
        return None

    def arguments_after(self, index):
        """The tokens belonging to the command at `index`, flags dropped."""
        return [token for token in self.own_tokens(index)
                if not token.startswith("-")]

    def own_tokens(self, index):
        """The tokens belonging to the command at `index`, flags included.

        `arguments_after` drops the flags, which is right when it is looking
        for a filename and wrong for a window: `-n 20` is the whole answer.
        """
        span = []
        for token in self.tokens[index + 1:]:
            if token in _COMMAND_SEPARATORS:
                break
            span.append(token)
        return span


def _tokens(command):
    """A shell command split the way a shell would split it.

    punctuation_chars is what puts a semicolon or a pipe in a token of its own
    instead of gluing it to the word beside it, which is what makes a separator
    recognisable at all. A command the lexer refuses — an unbalanced quote is
    the usual cause — falls back to a regex split rather than to nothing: a
    rough tokenisation still finds a read-like word and a filename.
    """
    if not isinstance(command, str) or not command:
        return []
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        return list(lexer)
    except Exception:
        return [token for token in _ROUGH_TOKEN_SPLIT.split(command) if token]


def _is_read_like(token):
    """Whether a token is one of the read-like words, path and all.

    The basename is what is compared, so an absolute path to one of them counts
    the same as the bare word.
    """
    return os.path.basename(token) in READ_LIKE_COMMANDS


def _line_count(span):
    """How many lines a head or a tail was asked for, defaulting to ten.

    Ten is what both commands do when given no count, so a bare `head file` is
    as partial a read as `head -n 10 file` and says so with the same number.
    """
    for position, token in enumerate(span):
        if token == _COUNT_FLAG:
            count = line_number(_next_token(span, position))
            if count:
                return count
        short = _SHORT_COUNT.match(token)
        if short:
            return int(short.group(1))
    return _DEFAULT_HEAD_TAIL_LINES


def _sed_range(span):
    """The lines a `sed -n '1,50p'` selected, or None when it selected none.

    A sed with no print script is not a partial read — it streams the file
    through whatever it was given and the whole of it goes past. Only the
    range-and-print form names a window, so only that form answers here.
    """
    for token in span:
        match = _SED_RANGE.match(token)
        if not match:
            continue
        first, last = match.group(1), match.group(2)
        if last is None:
            return ReadWindow.at(first)
        return ReadWindow.between(first, last)
    return None


def _next_token(span, position):
    return span[position + 1] if position + 1 < len(span) else None
