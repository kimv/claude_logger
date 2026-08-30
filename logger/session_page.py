"""The page a truncated id in the panel opens when it is clicked.

session_panel.py boxes every id to four characters, because that is what makes
the columns line up and what log_format has always done. Four characters is not
something you can paste back into `file_read_tail.py`, so each one is an OSC 8
hyperlink, and this is what it points at: one HTML file per session, written
beside the database being watched, listing every agent's *full* id along with
what it read and which skills it loaded.

Two tables, and the second is the point of the page. The first is one row per
agent — the summary the panel prints, spelled out. The second is one row per
read: what it was, which part of it was read, and what that cost. The panel has
a line per agent and no room for a hundred paths, so the count on that line is
all it can say; the count on this page is a link down to the reads it counted.

Every name is written out in full beside the id it belongs to. The panel pairs
the two with a `/` and cuts the name to twenty characters to keep its columns —
here there is room for both, so the name goes under the id rather than beside
it, and nothing is cut.

The skills column is the other half of what the page is for. The panel cuts a
long skill list to keep the numbers where they are; here every name is written
out, one per line, and the `whole session` row carries the distinct set the
session pulled in altogether.

The context column is that agent's own window when it was last measured, and
is the one figure here that was recorded rather than estimated — see the
session panel's own note on why it must not be compared with the token column
beside it. The `whole session` row leaves it empty rather than summing it:
every agent has a window of its own and a sum of several is a number nobody
paid, which is the same rule that row already follows for the token families.

The `read` column on the second table is what part of the file the call asked
for, and it is the one column that changes how the figure beside it should be
read. `whole file` is the ordinary case. Anything else — `lines 40-99`,
`first 20 lines`, `matching lines only` — means the estimate beside it is still
the whole file's cost while only a slice of that reached the context. The
estimate is deliberately not scaled down; see
notes/features/telemetry/adrs/partialReadsNamedNotDeducted.md for why, and the
sentence above the table says the same thing to whoever is reading the page.

The token column is one figure per agent, not two, for the reason in
notes/features/telemetry/adrs/costedByModelRan.md: an
agent runs one model, so only one of the two estimates in `file_reads` is its
bill. The model is spelled out beside it in the form the log recorded —
`claude-sonnet-5` rather than the panel's one-word family — and the
`whole session` row carries one labelled figure per family the session used,
since a session is not an agent and its agents need not agree.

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

import html
import os
import re

import model_family
import session_tree
from field_display import MISSING_VALUE
from log_values import MAIN_AGENT_ID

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

# What the `read` column says for a call that asked for the whole file, which
# is what most calls do. A word rather than the em dash every other missing
# value gets: a NULL read_range is an answer and not a gap, the same way the
# main thread's NULL parent is.
_WHOLE_FILE = "whole file"

# The anchor each agent's block of reads carries, and the one the reads table
# as a whole does. The summary table's file counts link to these, which is what
# turns a count into the list it counted.
_READS_ANCHOR = "reads"
_AGENT_READS_ANCHOR = "reads-{}"

# A read_at is the ISO time_utils.current_iso wrote. Only the clock part is
# worth a column here — every read on the page happened in the same session, so
# the date is the same on every row and says nothing.
_TIME_SEPARATOR = "T"
_SECONDS_LENGTH = len("00:00:00")

_STYLE = """
  body { font: 14px/1.5 system-ui, sans-serif; margin: 2rem; }
  h1 { font-size: 1.1rem; font-weight: 600; }
  h1 code { font-weight: 400; }
  table { border-collapse: collapse; margin-top: 1rem; }
  th, td { padding: .35rem .75rem; text-align: left;
           border-bottom: 1px solid #ddd; vertical-align: top; }
  th { font-weight: 600; }
  td.n { text-align: right; font-variant-numeric: tabular-nums; }
  td.n small { color: #666; font-size: .85em; }
  td.s { white-space: nowrap; color: #8a6d00; }
  code { font-family: ui-monospace, monospace; }
  .note { color: #a33; font-size: .85em; display: block; }
  .name { color: #555; font-size: .9em; display: block; }
  h2 { font-size: 1rem; font-weight: 600; margin-top: 2rem; }
  p.lede { color: #555; max-width: 46rem; margin: .5rem 0 0; }
  tr.who th { padding-top: 1rem; font-weight: 600; }
  tr.who th code { font-weight: 400; }
  td.w { white-space: nowrap; color: #555; }
  td.w.part { color: #a33; }
  td.f { max-width: 40rem; word-break: break-all; }
  .depth1 { padding-left: 1.5rem; }
  .depth2 { padding-left: 3rem; }
  .depth3 { padding-left: 4.5rem; }
  tr:target { background: #fdf3c8; }
  @media (prefers-color-scheme: dark) {
    body { background: #16181d; color: #e6e6e6; }
    th, td { border-bottom-color: #333; }
    td.n small { color: #999; }
    .note { color: #e88; }
    .name { color: #999; }
    p.lede { color: #aaa; }
    td.w { color: #999; }
    td.w.part { color: #e88; }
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
            page.write(render(tree, reads))
        os.replace(temporary, path)
        return True
    except Exception:
        return False


def render(tree, reads=()):
    """The whole page, as one string.

    `reads` is what file_read_store.reads_by_agent returned for this session,
    and defaults to empty so a caller that has only a tree still gets a page —
    the summary table it always had, and a reads table saying nothing was
    recorded. A function of its two arguments and nothing else: it opens no
    database, which is what lets the panel decide when the page is worth
    rewriting by comparing the rows it already holds.
    """
    parents = session_tree.parent_ids(tree)
    rows = [_session_row(tree, reads)]
    rows.extend(_agent_row(depth, node, parents, tree, reads)
                for depth, node in session_tree.flatten(tree))
    return _DOCUMENT.format(
        session=html.escape(tree.session_id),
        refresh=_REFRESH_SECONDS,
        style=_STYLE,
        rows="\n".join(rows),
        reads=_reads_table(tree, reads))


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


def _session_row(tree, reads=()):
    """The session's own row: the main thread's reads, and the whole session's.

    Two rows rather than one, because they are two numbers a reader has to see
    together — the session line in the panel carries the first, and someone
    reading 142 there while the session read 194 needs the second in front of
    them.
    """
    return "\n".join([
        _row(_SESSION_ANCHOR, 0, "session", tree.session_id, _MISSING,
             tree.main, note=None, skills=tree.main_skills,
             model=tree.main_model, context=tree.main_context,
             name=tree.session_name, reads_anchor=_reads_anchor(
                 MAIN_AGENT_ID, reads)),
        _session_total_row(tree, reads),
    ])


def _session_total_row(tree, reads=()):
    """The `whole session` row: every agent's reads, costed model by model.

    No single model in its `model` cell, because a session is not an agent and
    the agents under it need not agree. Its tokens cell carries one figure per
    family the session used, each labelled — the same rule the panel's footer
    follows, and the same reason: two families are two sums over two sets of
    agents, and one number over both would be a total nobody paid.
    """
    return _row("total", 0, "whole session", _MISSING, _MISSING, tree.totals,
                note=None, skills=session_tree.skill_names(tree),
                model=None, tokens=_session_tokens(tree.totals),
                context=None, name=None,
                reads_anchor=_READS_ANCHOR if reads else None)


def _agent_row(depth, node, parents, tree, reads=()):
    parent_id = parents.get(node.agent_id)
    parent = tree.session_id + " (session)" if parent_id is None else parent_id
    return _row(_anchor(node.agent_id), depth + 1, "subagent", node.agent_id,
                parent, node.totals, note=_note(node), skills=node.skills,
                model=node.model, context=node.context, name=node.name,
                reads_anchor=_reads_anchor(node.agent_id, reads))


def _note(node):
    """Why this agent sits where it does, when its rows claimed otherwise.

    A synthesised agent gets one of two notes, because there are two ways to
    have no reads and they are different facts about the session. One has
    something under it and was placed by that; the other is a leaf, seen in
    `logs` and nowhere else. Saying "named as a parent" about the second would
    invent a child it never had.
    """
    if node.synthetic and node.children:
        return ("read nothing itself, so it is on the tree for what is under "
                "it rather than for anything it did")
    if node.synthetic:
        return ("has logged but read no files, so it is on the tree with no "
                "figures of its own")
    if node.unresolved:
        return ("parent unresolved — shown under the session; see "
                "notes/unknownLogValues.md for the causes")
    return None


def _row(anchor, depth, kind, agent_id, parent, totals, note, skills=(),
         model=None, tokens=None, context=None, name=None, reads_anchor=None):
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
        name=_name(name),
        parent=html.escape(parent),
        skills=_skills(skills),
        files=_files(totals, reads_anchor),
        model=_model(model),
        tokens=_agent_tokens(totals, model) if tokens is None else tokens,
        context=_context(context),
        note=gloss)


def _name(name):
    """What this agent or session is called, under the id it belongs to.

    Empty rather than the filler when nothing named it: an unnamed main thread
    is the ordinary case, not a gap, and a column of em dashes under every id
    would say otherwise. UNKNOWN_AGENT_NAME and UNKNOWN_SESSION_NAME arrive as
    themselves and print as themselves — those *are* claims, made by a row that
    looked and found nothing, and they read differently from silence.
    """
    if not name:
        return ""
    return '<span class="name">{}</span>'.format(html.escape(name))


def _files(totals, reads_anchor):
    """How many files this agent read, as a link to the reads it counted.

    A plain number when there is nothing to link to — an agent that read
    nothing, or a page rendered from a tree alone. The link is the whole reason
    the count is worth clicking: the panel can only ever print the number, and
    this is the page where the number opens.
    """
    if totals is None:
        return _MISSING
    count = "{:,}".format(totals.files)
    if reads_anchor is None:
        return count
    return '<a href="#{}">{}</a>'.format(html.escape(reads_anchor), count)


def _reads_anchor(agent_id, reads):
    """The anchor of this agent's block in the reads table, if it has one.

    None when the agent read nothing, so the count beside it stays a plain zero
    rather than a link to a heading that was never written.
    """
    if not any(read.agent_id == agent_id for read in reads):
        return None
    return _AGENT_READS_ANCHOR.format(_anchor(agent_id))


def _context(context):
    """How full this agent's window was, or the filler when nothing measured it.

    The same `_MISSING` filler an unmeasured read total gets, for the same
    reason: a zero would claim a window with nothing in it, and the three ways
    to reach here are all "not measured yet" rather than "measured as empty" —
    a first turn not yet on disk, an agent Claude Code started internally, and
    every row written before the column existed.
    """
    if context is None:
        return _MISSING
    return "{:,}".format(context)


def _model(model):
    """What the agent ran, written out in full rather than as its family.

    The panel has room for one word and prints `sonnet`; this has room for
    `claude-sonnet-5`, which is the answer to a different question — not
    "which estimate is this" but "what was actually running" — and the page is
    where the full form of everything goes.
    """
    return _MISSING if not model else "<code>{}</code>".format(
        html.escape(model))


def _agent_tokens(totals, model):
    """One agent's cost: the estimate for the model it ran, and nothing else.

    Both estimates are in `file_reads` and only one of them is this agent's
    bill — see notes/features/telemetry/adrs/costedByModelRan.md. An agent that
    never said what it ran gets the sonnet figure, which is the one the estimate
    measured, under a marked label saying so.
    """
    family = model_family.of(model)
    if totals is None:
        return _MISSING
    return _figure(model_family.tokens(totals, family), _label(family))


def _session_tokens(totals):
    """The session's cost, one labelled figure per family its agents used."""
    figures = []
    unrecorded = model_family.UNKNOWN in totals.families
    if unrecorded or model_family.SONNET in totals.families:
        figures.append(_figure(totals.sonnet.tokens,
                               _label(model_family.UNKNOWN if unrecorded
                                      else model_family.SONNET)))
    if model_family.OPUS in totals.families:
        figures.append(_figure(totals.opus.tokens, model_family.OPUS))
    return "<br>".join(figures) if figures else _MISSING


def _label(family):
    """The family as it is written beside a figure, marked when it is unknown.

    `sonnet (model unrecorded)` rather than the panel's bare `sonnet?`: the
    panel's `?` is explained by a legend the panel has nowhere to put, and this
    page is where there is room to just say it.
    """
    if family == model_family.UNKNOWN:
        return model_family.SONNET + " (model unrecorded)"
    return family


def _figure(value, label):
    """A token total and what it is a total of, or the filler for no estimate.

    `null` rather than a zero, and the same word the panel and the log print,
    because a total nothing was measured for is not a total of nothing.
    """
    figure = MISSING_VALUE if value is None else "{:,}".format(value)
    return "{} <small>{}</small>".format(figure, html.escape(label))


def _reads_table(tree, reads):
    """Every read this session made, grouped by the agent that made it.

    Tree order, not time order, so the two tables on the page agree and a count
    clicked in the first lands on the block it counted. Inside one agent the
    reads stay in the order the store returned them, which is the order they
    happened.

    An agent that read nothing has no block. Nothing links to one, and a
    heading over an empty list would say the agent is missing something rather
    than that it read nothing — which the summary table above already says, in
    the column meant for it.

    A read whose agent is not on the tree still gets a block, at the end, under
    the id it claims. It should not happen — an agent with a row in
    `file_reads` is an agent the tree builds a node for — but dropping a read
    because its agent could not be placed would lose the one thing this table
    exists to show.
    """
    if not reads:
        return _NO_READS
    grouped = _grouped_by_agent(reads)
    blocks = []
    for agent_id, name, model in _agents_in_order(tree):
        if agent_id in grouped:
            blocks.append(_reads_block(agent_id, name, model,
                                       grouped.pop(agent_id)))
    for agent_id, agent_reads in grouped.items():
        blocks.append(_reads_block(agent_id, None, None, agent_reads))
    return _READS_TABLE.format(rows="\n".join(blocks))


def _grouped_by_agent(reads):
    """{agent id: its reads, oldest first}, insertion ordered by first read."""
    grouped = {}
    for read in reads:
        grouped.setdefault(read.agent_id, []).append(read)
    return grouped


def _agents_in_order(tree):
    """(agent id, name, model) for the main thread and every node, as drawn above.

    The main thread first and by its own id rather than the session's: it is
    the agent that read, and MAIN_AGENT_ID is what its rows carry. Its name is
    the session's, which is the pairing the summary row above uses and the only
    name an ordinary main thread has.

    The model travels with them because it is what picks the estimate every
    read under that agent is costed on. It is a fact about the agent and not
    about the read — a `file_reads` row carries both estimates and no model —
    so it has to arrive from the tree or the figures below would disagree with
    the ones above.
    """
    yield MAIN_AGENT_ID, tree.session_name, tree.main_model
    for _, node in session_tree.flatten(tree):
        yield node.agent_id, node.name, node.model


def _reads_block(agent_id, name, model, reads):
    """One agent's heading and its reads, as table rows."""
    heading = _READS_HEADING.format(
        anchor=html.escape(_AGENT_READS_ANCHOR.format(_anchor(agent_id))),
        agent=html.escape(agent_id),
        name=_name(name))
    family = model_family.of(model)
    return "\n".join([heading]
                     + [_read_row(read, family) for read in reads])


def _read_row(read, family):
    """One read: when, by what tool, of what, how much of it, and what it cost."""
    window = read.read_range
    return _READ_ROW.format(
        time=html.escape(_clock(read.read_at)),
        tool=html.escape(read.tool_name or _MISSING),
        file=_path(read.file_path),
        part="w part" if window else "w",
        window=html.escape(window or _WHOLE_FILE),
        tokens=_read_tokens(read, family))


def _read_tokens(read, family):
    """This read's estimate, on the side the agent that made it is costed on.

    A `file_reads` row carries both estimates and no model, so which of them is
    this read's bill is not something the row can answer alone — the agent's
    model answers it, exactly as it does for the totals in the table above, and
    model_family reads the same two columns off an AgentRead that it reads off
    an AgentTotals. Costing a read on one side here while its agent's total is
    costed on the other is the one way these two tables could contradict each
    other, and it is why the family is threaded down rather than guessed at.

    `null` when nothing measured it, and never a zero: the read happened, and
    an estimate that could not be taken is not a cost of nothing.
    """
    value = model_family.tokens(read, family)
    return "null" if value is None else "{:,}".format(value)


def _path(file_path):
    """The file as the call named it, or the filler when it named none.

    A Glob over a directory and a Grep across a tree really did not read one
    file, and the store keeps a NULL there rather than naming the directory as
    though it had — so the page says nothing rather than inventing a path.
    """
    if not file_path:
        return _MISSING
    return "<code>{}</code>".format(html.escape(file_path))


def _clock(read_at):
    """The time of day a read happened, seconds precision.

    Every read on this page belongs to one session, so the date is the same on
    every row and carries nothing; the microseconds the column stores are
    below what anyone reads a page for. A value this cannot cut is printed
    whole rather than dropped — an unparseable timestamp is still when it says
    it was.
    """
    if not read_at:
        return _MISSING
    _, _, clock = read_at.partition(_TIME_SEPARATOR)
    return clock[:_SECONDS_LENGTH] if clock else read_at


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

# What the reads table says when the page was rendered from a tree alone, which
# is every caller that has no store to ask. Not an empty table: a table with no
# rows reads as a session that read nothing, and that is a different fact.
_NO_READS = """<h2 id="{anchor}">Every read</h2>
<p class="lede">No individual reads were passed to this page.</p>""".format(
    anchor=_READS_ANCHOR)

# The reads table, and the sentence that has to sit above it. Every token
# figure on it is the whole file's estimate, including on the rows whose `read`
# column says only part of the file was asked for — so the reader is told that
# once, here, rather than on every partial row.
_READS_TABLE = """<h2 id="{anchor}">Every read</h2>
<p class="lede">One row per read, grouped by the agent that made it and in the
order it happened. Every token figure is the estimate for the <em>whole</em>
file: where the <code>read</code> column names a window, less than that reached
the context and the figure is an upper bound rather than what was spent.</p>
<table>
  <thead>
    <tr><th>time</th><th>tool</th><th>file</th><th>read</th><th>tokens</th></tr>
  </thead>
  <tbody>
{{rows}}
  </tbody>
</table>""".format(anchor=_READS_ANCHOR)

_READS_HEADING = """    <tr class="who" id="{anchor}">
      <th colspan="5"><code>{agent}</code>{name}</th>
    </tr>"""

_READ_ROW = """    <tr>
      <td class="w">{time}</td>
      <td>{tool}</td>
      <td class="f">{file}</td>
      <td class="{part}">{window}</td>
      <td class="n">{tokens}</td>
    </tr>"""

_ROW = """    <tr id="{anchor}">
      <td class="depth{depth}"><code>{agent}</code>{name}{note}</td>
      <td>{kind}</td>
      <td><code>{parent}</code></td>
      <td class="s">{skills}</td>
      <td class="n">{files}</td>
      <td>{model}</td>
      <td class="n">{tokens}</td>
      <td class="n">{context}</td>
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
        <th>files</th><th>model</th><th>tokens</th><th>context</th></tr>
  </thead>
  <tbody>
{rows}
  </tbody>
</table>
{reads}
</body>
</html>
"""
