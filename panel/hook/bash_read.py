"""What a shell command read, in the order the shell would have run it.

Read-likeness is judged on the first word of each simple command only, and a
sed told to edit in place is never a read — the predicate and its flag scan
are the ones scored in notes/features/architecture/todos/sedInPlaceLoggedAsRead.md.
Syntax only: whether an argument names a real file is file_read's question.
"""

import itertools
import os
import re
import shlex
from collections import namedtuple

from panel.hook.read_window import ReadWindow, line_number

READ_LIKE_COMMANDS = frozenset({
    "cat", "head", "tail", "less", "more", "grep", "egrep", "fgrep", "rg",
    "ag", "sed", "awk", "wc", "strings", "xxd", "hexdump", "od", "file",
})

_COMMAND_SEPARATORS = frozenset({
    "|", "||", "&", "&&", ";", ";;", "(", ")", "<", ">", ">>", "<<", "<<<",
})
_REDIRECTIONS = frozenset({"<", ">", ">>", "<<", "<<<"})
_CONTROL_OPERATORS = _COMMAND_SEPARATORS - _REDIRECTIONS

_ROUGH_TOKEN_SPLIT = re.compile(r"[\s|;&()<>]+")
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_KEYWORDS = frozenset({"if", "then", "elif", "else", "do", "while", "until",
                       "!", "{", "time"})

_NEWLINE = "\n"
_LINE_END = ";"
_PUNCTUATION = "();<>|&" + _NEWLINE
_WHITESPACE = " \t\r"
_HEREDOC = re.compile(r"(?<!<)<<(?!<)-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")

_HEAD_WORDS = frozenset({"head"})
_TAIL_WORDS = frozenset({"tail"})
_SED_WORDS = frozenset({"sed"})
_GREP_WORDS = frozenset({"grep", "egrep", "fgrep", "rg", "ag"})
_DEFAULT_HEAD_TAIL_LINES = 10

_COUNT_FLAG = "-n"
_BYTES_FLAG = "-c"
_FROM_LINE = re.compile(r"^\+(\d+)$")
_SHORT_COUNT = re.compile(r"^-(\d+)$")
_SED_RANGE = re.compile(r"^(\d+)(?:,(\d+))?p$")

_END_OF_OPTIONS = "--"
_IN_PLACE_LONG = "--in-place"
_ARGUMENT_TAKING_LETTERS = "efl"

Candidate = namedtuple("Candidate", "argument word")


class BashRead:
    """One shell command: what it may have read, and how much of each file."""

    def __init__(self, command):
        """The command split the way a shell would split it."""
        self.tokens = _tokens(command)

    def is_read_like(self):
        """Whether any simple command's first word reads a file."""
        return bool(self._read_words())

    def candidates(self):
        """Every argument of every read-like word, in command order.

        Each carries the word it belongs to, which is what `window` needs and
        what stops the answer being read off the wrong command.
        """
        for index in self._read_words():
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
            return _head_window(span)
        if name in _TAIL_WORDS:
            return _tail_window(span)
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

    def _read_words(self):
        """The command-word indices that read, an in-place sed excluded."""
        return [index for index in _command_words(self.tokens)
                if _is_read_like(self.tokens[index])
                and not self._rewrites(index)]

    def _rewrites(self, index):
        """Whether the word at `index` is a sed told to edit in place.

        The scan stops at a bare `--`: after it, an in-place flag is sed's
        script, and the file only streams past.
        """
        if os.path.basename(self.tokens[index]) not in _SED_WORDS:
            return False
        options = itertools.takewhile(
            lambda token: token != _END_OF_OPTIONS, self.own_tokens(index))
        return any(_is_in_place(token) for token in options)


def _tokens(command):
    """A shell command split the way a shell would split it.

    punctuation_chars puts a pipe or a semicolon in a token of its own, which
    is what makes a separator recognisable, and a newline outside quotes is
    one too: it ends a command the way a semicolon does. A command the lexer
    refuses — an unbalanced quote is the usual cause — falls back to a regex
    split rather than to nothing.
    """
    if not isinstance(command, str) or not command:
        return []
    command = _without_heredoc_bodies(command)
    try:
        lexer = shlex.shlex(command, posix=True,
                            punctuation_chars=_PUNCTUATION)
        lexer.whitespace = _WHITESPACE
        lexer.whitespace_split = True
        return [_line_end_as_separator(token) for token in lexer]
    except Exception:
        return [token for token in _ROUGH_TOKEN_SPLIT.split(command) if token]


def _without_heredoc_bodies(command):
    """The command without the lines a heredoc feeds to its command: they are
    that command's input, never commands, and a quote inside one would
    otherwise unbalance the whole line for the lexer."""
    kept, waiting = [], []
    for line in command.split(_NEWLINE):
        if waiting:
            if line.strip() == waiting[0]:
                waiting.pop(0)
            continue
        kept.append(line)
        waiting.extend(match.group(2) for match in _HEREDOC.finditer(line))
    return _NEWLINE.join(kept)


def _line_end_as_separator(token):
    """A run of punctuation holding a newline as the operator beside it, or a
    semicolon when the newline stood alone; every other token as it is."""
    if _NEWLINE not in token or token.strip(_PUNCTUATION):
        return token
    return token.replace(_NEWLINE, "") or _LINE_END


def _command_words(tokens):
    """The index of the first word of each simple command.

    Only that word says what a command does: `rm -rf build/file` deletes a
    file whose name merely mentions one, and `echo cat` prints a word.
    """
    words = []
    for start, stop in _simple_commands(tokens):
        index = _word_index(tokens, start, stop)
        if index is not None:
            words.append(index)
    return words


def _simple_commands(tokens):
    """(start, stop) index spans, split where a control operator sits."""
    spans, start = [], 0
    for index, token in enumerate(tokens):
        if token in _CONTROL_OPERATORS:
            spans.append((start, index))
            start = index + 1
    spans.append((start, len(tokens)))
    return spans


def _word_index(tokens, start, stop):
    """The command word within one simple command's span, or None.

    A redirection and its target, a leading NAME=value assignment and a
    shell keyword — the `do` of a loop, the `then` of a test — sit before the
    word without being it.
    """
    index = start
    while index < stop:
        if tokens[index] in _REDIRECTIONS:
            index += 2
        elif _ASSIGNMENT.match(tokens[index]) or tokens[index] in _KEYWORDS:
            index += 1
        else:
            return index
    return None


def _is_read_like(token):
    """Whether a token is one of the read-like words, path and all."""
    return os.path.basename(token) in READ_LIKE_COMMANDS


def _is_in_place(token):
    """Whether one sed flag token means in-place, bundled or long.

    In a short bundle the scan stops at the first of `e`, `f`, `l`, since
    each takes the rest as its argument; long options match by prefix
    because GNU accepts any unambiguous abbreviation of `--in-place`.
    """
    if token.startswith(_END_OF_OPTIONS):
        return _IN_PLACE_LONG.startswith(token.split("=")[0])
    if not token.startswith("-"):
        return False
    for letter in token[1:]:
        if letter == "i":
            return True
        if letter in _ARGUMENT_TAKING_LETTERS:
            return False
    return False


def _head_window(span):
    """What a head asked for: `-c` counts bytes, anything else lines."""
    count = _byte_count(span)
    if count:
        return ReadWindow.first_bytes(count)
    return ReadWindow.first_lines(_line_count(span))


def _tail_window(span):
    """What a tail asked for: `-c` counts bytes, `-n +5` starts at line five
    and runs to the end, anything else is the last lines."""
    count = _byte_count(span)
    if count:
        return ReadWindow.last_bytes(count)
    first = _from_line(span)
    if first:
        return ReadWindow.onwards(first)
    return ReadWindow.last_lines(_line_count(span))


def _byte_count(span):
    """The count after a `-c`, or None when the command counted lines."""
    for position, token in enumerate(span):
        if token == _BYTES_FLAG:
            return line_number(_next_token(span, position))
    return None


def _from_line(span):
    """The line a `tail -n +N` starts at, or None for a tail counting back."""
    for position, token in enumerate(span):
        if token == _COUNT_FLAG:
            match = _FROM_LINE.match(_next_token(span, position) or "")
            if match:
                return line_number(match.group(1))
    return None


def _line_count(span):
    """How many lines a head or a tail was asked for, defaulting to ten.

    Ten is what both commands do when given no count, so a bare `head file`
    is as partial a read as `head -n 10 file` and says so.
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

    A sed with no print script streams the whole file past, so only the
    range-and-print form names a window.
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
