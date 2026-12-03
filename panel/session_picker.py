"""Asks which session `--search` draws: the recorded ones as a numbered list,
a page at a time, then a number off it;
notes/features/telemetry/adrs/searchPicksSession.md.
"""

from panel import recent_sessions, session_list

PAGE = 20

_QUESTION = "Session to draw, 1 to {} (Ctrl+C leaves): "
_QUESTION_WITH_OLDER = ("Session to draw, 1 to {} (Enter lists older ones, "
                        "Ctrl+C leaves): ")
_NOT_LISTED = "That is not a number from 1 to {}."
_NO_TEXT = "?"
_NOBODY_TO_ASK = ("claude-panel: --search asks which session to draw, and "
                  "stdin is not a terminal.")
_NOTHING_RECORDED = "claude-panel: no session has been recorded in {} yet."


def pick(db_path, answers, out, width, unicode_safe=True):
    """The id of the session picked, or None when the person left without one;
    exits saying why when nobody can be asked or there is nothing to list. The
    list is painted only when `out` is a terminal."""
    if answers is None or not answers.isatty():
        raise SystemExit(_NOBODY_TO_ASK)
    sessions = recent_sessions.newest(db_path)
    if not sessions:
        raise SystemExit(_NOTHING_RECORDED.format(db_path))
    rows = session_list.lines(sessions, width, unicode_safe, out.isatty())
    number = _asked(rows, answers, out)
    return None if number is None else sessions[number - 1].session_id


def _asked(rows, answers, out):
    """The number of the row picked, asked until it is one on the screen, an
    empty line listing the next page; None when Ctrl+C or Ctrl+D leaves."""
    shown = _list_page(rows, 0, out)
    try:
        while True:
            typed = _answer(shown, len(rows), answers, out)
            if _is_listed(typed, shown):
                return int(typed)
            if not typed and shown < len(rows):
                shown = _list_page(rows, shown, out)
            else:
                print(_NOT_LISTED.format(shown), file=out)
    except (KeyboardInterrupt, EOFError):
        print(file=out)
        return None


def _list_page(rows, shown, out):
    """Prints the page after the `shown` rows; how many are shown with it."""
    page = rows[shown:shown + PAGE]
    for row in page:
        print(row, file=out)
    return shown + len(page)


def _answer(shown, count, answers, out):
    """The line typed under the question, _NO_TEXT for bytes that are none;
    EOFError once there is nothing more to read."""
    question = _QUESTION_WITH_OLDER if shown < count else _QUESTION
    print(question.format(shown), end="", file=out, flush=True)
    try:
        typed = answers.readline()
    except UnicodeDecodeError:
        return _NO_TEXT
    if not typed:
        raise EOFError
    return typed.strip()


def _is_listed(typed, shown):
    """Whether the line typed is the number of one of the `shown` rows."""
    try:
        return 1 <= int(typed) <= shown
    except ValueError:
        return False
