"""The page a truncated id in the panel opens when it is clicked.

session_panel.py boxes every id to four characters, because that is what makes
the columns line up and what log_format has always done. Four characters is not
something you can paste back into `file_read_tail.py`, so each one is an OSC 8
hyperlink, and this is what it points at: one HTML file per session, written
beside the database being watched, listing every agent's *full* id along with
what it read and which skills it loaded.

The skills column is the other half of what the page is for. The panel cuts a
long skill list to keep the numbers where they are; here every name is written
out, one per line, and the `whole session` row carries the distinct set the
session pulled in altogether.

A local file rather than a server. A server would give tidier URLs and live
data, but it would put a socket and a thread inside a script that is otherwise
a poll loop, and it would have to be running for the link to work — where a
file stays clickable after the panel has been closed. `file://` is what
xdg-open hands to the browser, and the browser opens it; a `data:` URL would
have been smaller still, but Firefox refuses to navigate to one from the
command line, so it is not an option.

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

import html
import os
import re

import session_tree
from log_store import MAIN_AGENT_ID

_FILE_PREFIX = "session-"
_FILE_SUFFIX = ".html"
_TEMPORARY_SUFFIX = ".tmp"

# What survives in a filename or an HTML anchor. Everything else becomes a
# dash: this is a name, not an encoding, and it never has to be reversed.
_UNSAFE = re.compile(r"[^A-Za-z0-9._-]")
_REPLACEMENT = "-"

# The anchor the session's own row carries, and the one the main thread's does.
# MAIN_AGENT_ID contains spaces and dashes at both ends, which _UNSAFE would
# flatten into something no more readable than a fixed word, so it gets the
# fixed word.
_SESSION_ANCHOR = "session"
_MAIN_ANCHOR = "main"

# How often a tab left open re-reads the page. The panel rewrites the file as
# the session runs, and a browser has no way to know that happened, so a page
# opened at 10:00 would still be showing 10:00 an hour later. Five seconds is
# slower than the panel's own second and fast enough that the two never look
# like they disagree.
_REFRESH_SECONDS = 5

_MISSING = "—"

_STYLE = """
  body { font: 14px/1.5 system-ui, sans-serif; margin: 2rem; }
  h1 { font-size: 1.1rem; font-weight: 600; }
  h1 code { font-weight: 400; }
  table { border-collapse: collapse; margin-top: 1rem; }
  th, td { padding: .35rem .75rem; text-align: left;
           border-bottom: 1px solid #ddd; vertical-align: top; }
  th { font-weight: 600; }
  td.n { text-align: right; font-variant-numeric: tabular-nums; }
  td.s { white-space: nowrap; color: #8a6d00; }
  code { font-family: ui-monospace, monospace; }
  .note { color: #a33; font-size: .85em; display: block; }
  .depth1 { padding-left: 1.5rem; }
  .depth2 { padding-left: 3rem; }
  .depth3 { padding-left: 4.5rem; }
  tr:target { background: #fdf3c8; }
  @media (prefers-color-scheme: dark) {
    body { background: #16181d; color: #e6e6e6; }
    th, td { border-bottom-color: #333; }
    .note { color: #e88; }
    td.s { color: #d7b400; }
    tr:target { background: #4a4020; }
  }
"""


def page_path(db_path, session_id):
    """Where this session's page goes: beside the database being watched.

    One rule that answers for the default logs root, for `--env test` and for
    an explicit `--db` alike, because in every case the database is the thing
    the panel was pointed at and the page describes what is in it.
    """
    directory = os.path.dirname(os.path.abspath(db_path))
    return os.path.join(
        directory, _FILE_PREFIX + safe_name(session_id) + _FILE_SUFFIX)


def url(path, agent_id=None):
    """The `file://` URL for the page, or for one agent's row in it."""
    address = "file://" + _quote(os.path.abspath(path))
    if agent_id is None:
        return address
    return address + "#" + _anchor(agent_id)


def write(path, tree):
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
            page.write(render(tree))
        os.replace(temporary, path)
        return True
    except Exception:
        return False


def render(tree):
    """The whole page, as one string."""
    parents = session_tree.parent_ids(tree)
    rows = [_session_row(tree)]
    rows.extend(_agent_row(depth, node, parents, tree)
                for depth, node in session_tree.flatten(tree))
    return _DOCUMENT.format(
        session=html.escape(tree.session_id),
        refresh=_REFRESH_SECONDS,
        style=_STYLE,
        rows="\n".join(rows))


def _skills(names):
    """One agent's skills, spelled out in full.

    The panel cuts this list when the pane is narrow; the page is where it is
    never cut, which is half of why the page exists at all. Each name on its
    own line rather than comma separated, because a column of names is
    scannable down the page in a way a run of them is not, and the page has the
    vertical room the panel does not.
    """
    if not names:
        return _MISSING
    return "<br>".join("<code>{}</code>".format(html.escape(name))
                       for name in names)


def safe_name(value):
    """A value reduced to what is safe in a filename and in an anchor."""
    return _UNSAFE.sub(_REPLACEMENT, value)


def _anchor(agent_id):
    if agent_id is None:
        return _SESSION_ANCHOR
    if agent_id == MAIN_AGENT_ID:
        return _MAIN_ANCHOR
    return safe_name(agent_id)


def _inside_intended_directory(path):
    """Whether the page is about to be written where it was meant to go.

    page_path builds the name from a session id that came from argv. The name
    can no longer traverse anywhere after safe_name, but checking the resolved
    path is what makes that a guarantee rather than a claim about a regex.
    """
    resolved = os.path.realpath(path)
    directory = os.path.realpath(os.path.dirname(path))
    return os.path.dirname(resolved) == directory


def _session_row(tree):
    """The session's own row: the main thread's reads, and the whole session's.

    Two rows rather than one, because they are two numbers a reader has to see
    together — the session line in the panel carries the first, and someone
    reading 142 there while the session read 194 needs the second in front of
    them.
    """
    return "\n".join([
        _row(_SESSION_ANCHOR, 0, "session", tree.session_id, _MISSING,
             tree.main, note=None, skills=tree.main_skills),
        _row("total", 0, "whole session", _MISSING, _MISSING, tree.totals,
             note=None, skills=session_tree.skill_names(tree)),
    ])


def _agent_row(depth, node, parents, tree):
    parent_id = parents.get(node.agent_id)
    parent = tree.session_id + " (session)" if parent_id is None else parent_id
    return _row(_anchor(node.agent_id), depth + 1, "subagent", node.agent_id,
                parent, node.totals, note=_note(node), skills=node.skills)


def _note(node):
    """Why this agent sits where it does, when its rows claimed otherwise.

    A synthesised agent gets one of two notes, because there are two ways to
    have no reads and they are different facts about the session. One was
    named as a parent by an agent that did read; the other was seen only
    reaching for a skill. Saying "named as a parent" about the second would
    invent a child it never had.
    """
    if node.synthetic and node.children:
        return ("named as a parent by another agent, but read nothing itself, "
                "so nothing else about it was recorded")
    if node.synthetic:
        return ("seen only on a Skill Triggered row — it read no files, so "
                "nothing else about it was recorded, its parent included")
    if node.unresolved:
        return ("parent unresolved — shown under the session; see "
                "notes/Unknown log values.md for the causes")
    return None


def _row(anchor, depth, kind, agent_id, parent, totals, note, skills=()):
    files = _MISSING if totals is None else "{:,}".format(totals.files)
    unmeasured = 0 if totals is None else totals.unmeasured
    gloss = "" if note is None else _NOTE.format(text=html.escape(note))
    if unmeasured:
        gloss += _NOTE.format(text="{} of {} reads were not measured".format(
            unmeasured, totals.files))
    return _ROW.format(
        anchor=html.escape(anchor),
        depth=min(depth, 3),
        kind=html.escape(kind),
        agent=html.escape(agent_id),
        parent=html.escape(parent),
        skills=_skills(skills),
        files=files,
        sonnet=_tokens(totals, "sonnet_tokens"),
        opus=_tokens(totals, "opus_tokens"),
        note=gloss)


def _tokens(totals, field):
    """A token total, or the filler when nothing under it was measured.

    `null` rather than a zero, and the same word the panel and the log print,
    because a total nothing was measured for is not a total of nothing.
    """
    if totals is None:
        return _MISSING
    value = getattr(totals, field)
    return "null" if value is None else "{:,}".format(value)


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


_NOTE = '<span class="note">{text}</span>'

_ROW = """    <tr id="{anchor}">
      <td class="depth{depth}"><code>{agent}</code>{note}</td>
      <td>{kind}</td>
      <td><code>{parent}</code></td>
      <td class="s">{skills}</td>
      <td class="n">{files}</td>
      <td class="n">{sonnet}</td>
      <td class="n">{opus}</td>
    </tr>"""

_DOCUMENT = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="refresh" content="{refresh}">
<title>Reads and skills — session {session}</title>
<style>{style}</style>
</head>
<body>
<h1>Reads and skills for session <code>{session}</code></h1>
<table>
  <thead>
    <tr><th>agent</th><th>what</th><th>parent</th><th>skills</th>
        <th>files</th><th>sonnet</th><th>opus</th></tr>
  </thead>
  <tbody>
{rows}
  </tbody>
</table>
</body>
</html>
"""
