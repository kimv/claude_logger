"""Where the page a clicked id opens is written, and what its URL is.

session_panel.py boxes every id to four characters, because that is what makes
the columns line up and what log_format has always done. Four characters is not
something you can paste back into `file_read_tail.py`, so each one is an OSC 8
hyperlink, and this is what it points at: one HTML file per session, written
beside the database being watched, listing every agent's *full* id along with
what it read and which skills it loaded.

What the page says is session_page_format.py's, and which anchor a link lands
on is page_anchors.py's. What is here is the file: where it goes, how it is
written, the `file://` URL that reaches it, and the one page per session the
panel holds while it runs.

A local file rather than a server. A server would give tidier URLs and live
data, but it would put a socket and a thread inside a script that is otherwise
a poll loop, and it would have to be running for the link to work — where a
file stays clickable after the panel has been closed. `file://` is what
xdg-open hands to the browser, and the browser opens it; a `data:` URL would
have been smaller still, but Firefox refuses to navigate to one from the
command line, so it is not an option.

`Pages` is what the panel holds: one of these pages per session on its frame,
made on demand and then kept, because an agent id is only unique inside the
session that spawned it.

The page is rewritten only when the aggregate rows change. It is derived
entirely from those rows, so "the rows are equal" and "the page would be
identical" are the same statement — which is why session_panel compares the
rows it already has rather than diffing the file. A panel left running for an
hour would otherwise write the same bytes 3,600 times.

Writing is atomic: to a temporary name in the same directory, then os.replace.
A browser reading the page while it is written sees the old one or the new one,
never half of each. The write is also the one thing here that touches the
filesystem, so it catches everything and returns False — a page that could not
be written must not take down the panel it belongs to.

The file is named after an argument, which is the part worth being careful
about. The session id comes from argv, so it is reduced to characters that
cannot traverse a path, and the resolved path is checked to still sit directly
inside the directory it was meant for before anything is written.
"""

import os

import page_anchors
import session_page_format
import session_tree

_FILE_PREFIX = "session-"
_FILE_SUFFIX = ".html"
_TEMPORARY_SUFFIX = ".tmp"


def page_path(db_path, session_id):
    """Where this session's page goes: beside the database being watched.

    One rule that answers for the default logs root, for `--env test` and for
    an explicit `--db` alike, because in every case the database is the thing
    the panel was pointed at and the page describes what is in it.
    """
    directory = os.path.dirname(os.path.abspath(db_path))
    return os.path.join(
        directory,
        _FILE_PREFIX + page_anchors.safe_name(session_id) + _FILE_SUFFIX)


def url(path, agent_id=None):
    """The `file://` URL for the page, or for one agent's row in it."""
    address = "file://" + _quote(os.path.abspath(path))
    if agent_id is None:
        return address
    return address + "#" + page_anchors.of_agent(agent_id)


def write(path, tree, reads=()):
    """The page for this tree, written atomically. Returns whether it landed.

    Everything is caught. This is the only part of the panel that writes
    anything, and a page that could not be written is a click that does
    nothing — which is worth strictly less than the panel that is still
    drawing.
    """
    try:
        if not _inside_intended_directory(path):
            return False
        temporary = path + _TEMPORARY_SUFFIX
        with open(temporary, "w", encoding="utf-8") as page:
            page.write(session_page_format.render(tree, reads))
        os.replace(temporary, path)
        return True
    except Exception:
        return False


def _inside_intended_directory(path):
    """Whether the page is about to be written where it was meant to go.

    page_path builds the name from a session id that came from argv. The name
    can no longer traverse anywhere after safe_name, but checking the resolved
    path is what makes that a guarantee rather than a claim about a regex.
    """
    resolved = os.path.realpath(path)
    directory = os.path.realpath(os.path.dirname(path))
    return os.path.dirname(resolved) == directory


def _quote(path):
    """A filesystem path as a URL needs it: the few characters that matter.

    Not a full percent-encoder. The path is the logs directory plus a name
    safe_name already reduced, so the only characters that can appear and would
    be read as URL syntax are these.
    """
    for character, escaped in (("%", "%25"), ("#", "%23"), ("?", "%3F"),
                               (" ", "%20")):
        path = path.replace(character, escaped)
    return path


class _Writer:
    """One session's page, and the URLs into it.

    Held as an object rather than a closure because the panel has to be able to
    say two things to it — here are new rows, and what is the URL for this
    agent — and because the path it writes to is worth being able to print.
    """

    def __init__(self, path):
        self.path = path

    def refresh(self, poll, session_id):
        write(self.path, session_tree.build(session_id, poll), poll.reads)

    def url_of(self, agent_id):
        return url(self.path, agent_id)


class Pages:
    """The click-through page for each session on the frame.

    One page per session, each written beside the database and named after its
    own session, so a frame holding three sessions writes the same three files
    three single-session panels would have — and `write` above keeps knowing
    nothing about a frame that holds more than one tree. It could not usefully
    share one: an agent id is only unique inside the session that spawned it,
    so a page covering several would need a two-part anchor.

    Writers are made on demand and then kept. A session that falls out of the
    window can come back into it, and holding the path is cheaper than deciding
    when it is safe to forget one.
    """

    def __init__(self, db_path):
        self.db_path = db_path
        self._writers = {}

    def refresh(self, polls):
        """Rewrite the page of every session on this tick's frame."""
        for session_id, poll in polls:
            self._writer(session_id).refresh(poll, session_id)

    def url_for(self, session_id):
        """The callable that turns this session's agent ids into URLs."""
        return self._writer(session_id).url_of

    def paths(self):
        """Every page written so far, for a caller that wants to name them."""
        return [writer.path for writer in self._writers.values()]

    def _writer(self, session_id):
        if session_id not in self._writers:
            self._writers[session_id] = _Writer(
                page_path(self.db_path, session_id))
        return self._writers[session_id]
