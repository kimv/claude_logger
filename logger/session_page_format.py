"""A session's tree and its reads, as the HTML of one page.

The rendering half of session_page.py. Everything here is a function of the
tree and the read rows it is handed and of nothing else — it opens no database
and writes no file, which is what lets the panel decide a page is worth
rewriting by comparing rows it already holds rather than by diffing the file
that would be written.

Two tables, and the second is the point of the page. The first is one row per
agent — the summary the panel prints, spelled out. The second is one row per
read: what it was, which part of it was read, and what that cost. The panel has
a line per agent and no room for a hundred paths, so the count on that line is
all it can say; the count on this page is a link down to the reads it counted.
Which anchor that link lands on is page_anchors.py's to say, for both halves.

Every name is written out in full beside the id it belongs to. The panel pairs
the two with a `/` and cuts the name to twenty characters to keep its columns —
here there is room for both, so the name goes under the id rather than beside
it, and nothing is cut. The skills column is the same trade: the panel cuts a
long list, and here every name is written out, one per line.

The context column is that agent's own window when it was last measured, and is
the one figure here that was recorded rather than estimated — see the session
panel's own note on why it must not be compared with the token column beside
it. The `whole session` row leaves it empty rather than summing it: every agent
has a window of its own and a sum of several is a number nobody paid, which is
the same rule that row already follows for the token families.

The `read` column on the second table is the one column that changes how the
figure beside it should be read, and it says one of three things. `whole file`
is the ordinary case. A window — `lines 40-99`, `first 20 lines`, `matching
lines only` — means the estimate is still the whole file's cost while only a
slice of that reached the context; it is deliberately not scaled down, see
notes/features/telemetry/adrs/partialReadsNamedNotDeducted.md. `output only`
means no file was measured and the figure is what the call printed, which is
the one case where it is exactly what reached the context rather than a bound
over it — notes/features/telemetry/adrs/outputMeasuredWhenNoFile.md. The
sentence above the table says the same to whoever is reading the page.

The token column is one figure per agent, not two, for the reason in
notes/features/telemetry/adrs/costedByModelRan.md: an agent runs one model, so
only one of the two estimates in `file_reads` is its bill. The model is spelled
out beside it in the form the log recorded — `claude-sonnet-5` rather than the
panel's one-word family name — and the `whole session` row carries one labelled
figure per estimate column the session used, since a session is not an agent
and its
agents need not agree.

The effort column is the other half of that pair — see
notes/features/logger/adrs/modelEffortColumns.md. The panel joins the two into
one word, `sonnet/low`, because it has one column for both; here they are two
columns, which is what lets this page say which of the two absences an effort
is where the panel can only leave it out.

The stylesheet stays here with the markup rather than in a file of its own:
every column added changes both, and a split that has to be edited in lockstep
is not a seam.
"""

import html

import file_read_store
import model_family
import page_anchors
import session_cost
import session_tree
from field_display import MISSING_VALUE
from log_values import MAIN_AGENT_ID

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

# What the `read` column says for a call that named no file this could measure,
# whose figure is therefore what the call printed. Unlike the phrases beside
# it, this one qualifies where the estimate came from rather than how much of a
# file it covers — see notes/features/telemetry/adrs/outputMeasuredWhenNoFile.md.
_OUTPUT_ONLY = "output only"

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
    rows = [SummaryRow.for_session(tree, reads).html(),
            SummaryRow.for_whole_session(tree, reads).html()]
    rows.extend(SummaryRow.for_agent(depth, node, parents, tree, reads).html()
                for depth, node in session_tree.flatten(tree))
    return _DOCUMENT.format(
        session=html.escape(tree.session_id),
        refresh=_REFRESH_SECONDS,
        style=_STYLE,
        rows="\n".join(rows),
        reads=_reads_table(tree, reads))


class SummaryRow:
    """One row of the first table, escaped as it is built.

    Three constructors and no other way in, because the table has exactly three
    kinds of row — the session, the whole-session total, and one agent — and
    each fills its cells from a different object. The builder this replaces
    took thirteen positional-or-keyword arguments that every caller had to get
    right, and one of them, `tokens`, was a value on one call and a flag on the
    other two: passing a figure meant "the session's, one per family" and
    passing none meant "work it out from the totals and the model". That is now
    the difference between two constructors rather than a decision inside one.

    Escaping happens in `__init__` and nowhere else. The four cells that are
    plain text arrive raw and are escaped here; the six that are markup were
    built by the cell functions below, each of which escapes what it wraps.
    """

    def __init__(self, anchor, depth, kind, agent_id, parent, note, name,
                 skills, files, model, effort, tokens, context):
        """Every cell of the row, in the order the table declares them."""
        self.anchor = html.escape(anchor)
        self.depth = min(depth, 3)
        self.kind = html.escape(kind)
        self.agent = html.escape(agent_id)
        self.parent = html.escape(parent)
        self.note = note
        self.name = name
        self.skills = skills
        self.files = files
        self.model = model
        self.effort = effort
        self.tokens = tokens
        self.context = context

    @classmethod
    def for_session(cls, tree, reads=()):
        """The session's own row: the main thread's reads, under the session id.

        The session line in the panel carries these numbers, and someone
        reading 142 there while the session read 194 needs the row below this
        one in front of them — which is why the two are always drawn together.
        """
        return cls._of(page_anchors.SESSION, 0, "session", tree.session_id,
                       _MISSING, tree.main, notes=(), name=tree.session_name,
                       skills=tree.main_skills, model=tree.main_model,
                       effort=tree.main_effort, context=tree.main_context,
                       reads_anchor=_reads_anchor(MAIN_AGENT_ID, reads))

    @classmethod
    def for_whole_session(cls, tree, reads=()):
        """The `whole session` row: every agent's reads, costed model by model.

        No single model in its `model` cell, because a session is not an agent
        and the agents under it need not agree. Its tokens cell carries one
        figure per family the session used, each labelled — the same rule the
        panel's footer follows, and the same reason: two families are two sums
        over two sets of agents, and one number over both would be a total
        nobody paid.
        """
        return cls._of("total", 0, "whole session", _MISSING, _MISSING,
                       tree.totals, notes=(), name=None,
                       skills=session_tree.skill_names(tree), model=None,
                       effort=None, context=None,
                       tokens=_session_tokens(tree.totals),
                       reads_anchor=page_anchors.READS if reads else None)

    @classmethod
    def for_agent(cls, depth, node, parents, tree, reads=()):
        """One agent's row, indented to where the tree placed it."""
        parent_id = parents.get(node.agent_id)
        parent = (tree.session_id + " (session)" if parent_id is None
                  else parent_id)
        return cls._of(page_anchors.of_agent(node.agent_id), depth + 1,
                       "subagent", node.agent_id, parent, node.totals,
                       notes=_note(node), name=node.name, skills=node.skills,
                       model=node.model, effort=node.effort,
                       context=node.context,
                       reads_anchor=_reads_anchor(node.agent_id, reads))

    @classmethod
    def _of(cls, anchor, depth, kind, agent_id, parent, totals, notes, name,
            skills, model, effort, context, reads_anchor, tokens=None):
        """The cells every row shares, rendered from what the three have in common."""
        return cls(anchor, depth, kind, agent_id, parent,
                   note=_gloss(notes, totals), name=_name(name),
                   skills=_skills(skills), files=_files(totals, reads_anchor),
                   model=_model(model), effort=_effort(effort),
                   tokens=_agent_tokens(totals, model) if tokens is None
                   else tokens,
                   context=_context(context))

    def html(self):
        """The row as a `<tr>`."""
        return _ROW.format(**vars(self))


def _gloss(notes, totals):
    """Why this agent sits where it does, and how much of it went unmeasured.

    Both are red notes under the id, and a row can carry either, both or
    neither — the placement is a fact about the tree and the count is a fact
    about the reads, so one never stands in for the other. The placement can
    be two facts at once, and each gets a line of its own for the same reason.
    """
    unmeasured = 0 if totals is None else totals.unmeasured
    gloss = "".join(_NOTE.format(text=html.escape(text)) for text in notes)
    if unmeasured:
        gloss += _NOTE.format(text="{} of {} reads were not measured".format(
            unmeasured, totals.files))
    return gloss


def _note(node):
    """Why this agent sits where it does, when its rows claimed otherwise.

    A synthesised agent gets one of two notes, because there are two ways to
    have no reads and they are different facts about the session. One has
    something under it and was placed by that; the other is a leaf, seen in
    `logs` and nowhere else. Saying "named as a parent" about the second would
    invent a child it never had.

    An unresolved parent is a third fact and stands beside them rather than
    behind them: an agent that has logged and not yet read is both, and the
    panel draws a red `?` it delegates to this page to explain.
    """
    notes = []
    if node.synthetic and node.children:
        notes.append("read nothing itself, so it is on the tree for what is "
                     "under it rather than for anything it did")
    elif node.synthetic:
        notes.append("has logged but read no files, so it is on the tree with "
                     "no figures of its own")
    if node.unresolved:
        notes.append("parent unresolved — shown under the session; see "
                     "notes/unknownLogValues.md for the causes")
    return notes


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
    return page_anchors.reads_of_agent(agent_id)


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

    The panel has room for one word and prints `haiku`; this has room for
    `claude-haiku-4-5-20251001`, which is the answer to a different question —
    not "which generation is this" but "what was actually running" — and the
    page is where the full form of everything goes.
    """
    return _MISSING if not model else "<code>{}</code>".format(
        html.escape(model))


def _effort(effort):
    """What the agent ran at, as the row stored it.

    The panel writes this after the model as `sonnet/low` and prints nothing at
    all when nothing observed one, because a fourth gap in a unit column costs
    width the pane does not have. The page is the other end of that trade: it
    has a column, so UNKNOWN_EFFORT is written out as itself the way an
    unrecorded model already is, and only a NULL — a row from before the column
    existed — gets the filler. The two are different answers and this is where
    there is room to say which — see notes/unknownLogValues.md.

    `none` is neither of them. It is a model that takes no effort parameter,
    observed and recorded as having none.
    """
    return _MISSING if not effort else "<code>{}</code>".format(
        html.escape(effort))


def _agent_tokens(totals, model):
    """One agent's cost: the estimate for the model it ran, and nothing else.

    Both estimates are in `file_reads` and only one of them is this agent's
    bill — see notes/features/telemetry/adrs/costedByModelRan.md. An agent that
    never said what it ran gets the sonnet figure, which is the one the estimate
    measured, under a marked label saying so.
    """
    cost = session_cost.of_agent(totals, model)
    if cost is None:
        return _MISSING
    return _figure(cost.tokens, _label(cost))


def _session_tokens(totals):
    """The session's cost, one labelled figure per family its agents used.

    The unmeasured count each figure carries is deliberately not printed here.
    The panel marks its figures with a `+` because a pane has one line and no
    room to say why; this page has room, and the row these figures sit on
    already carries `N of M reads were not measured` in words. A `+` as well
    would be the same fact told twice, at a coarser resolution than the
    sentence beside it.
    """
    figures = [_figure(cost.tokens, _label(cost))
               for cost in session_cost.of_session(totals)]
    return "<br>".join(figures) if figures else _MISSING


def _label(cost):
    """The family as it is written beside a figure, marked when it is unknown.

    `sonnet (model unrecorded)` rather than the panel's bare `sonnet?`: the
    panel's `?` is explained by a legend the panel has nowhere to put, and this
    page is where there is room to just say it. Which of the two it is, is
    session_cost's `unrecorded` — the same answer the panel's mark is drawn
    from, written out rather than painted.
    """
    if cost.unrecorded:
        return cost.family + " (model unrecorded)"
    return cost.family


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
        anchor=html.escape(page_anchors.reads_of_agent(agent_id)),
        agent=html.escape(agent_id),
        name=_name(name))
    family = model_family.of(model)
    return "\n".join([heading]
                     + [_read_row(read, family) for read in reads])


def _read_row(read, family):
    """One read: when, by what tool, of what, how much of it, and what it cost."""
    window = _window(read)
    return _READ_ROW.format(
        time=html.escape(_clock(read.read_at)),
        tool=html.escape(read.tool_name or _MISSING),
        file=_path(read.file_path),
        part="w" if window == _WHOLE_FILE else "w part",
        window=html.escape(window),
        tokens=_read_tokens(read, family))


def _window(read):
    """What the `read` column says, which is what qualifies the figure beside it.

    Three answers rather than two. `whole file` is the ordinary case; a phrase
    from `read_range` means the estimate is the whole file's cost while only a
    slice of it reached the context; and `output only` means no file was
    measured at all and the figure is what the call printed — a Bash pipeline,
    a Grep over a directory. The last is the one case where the figure is
    exactly what reached the context rather than a bound over it.
    """
    if read.estimate_of == file_read_store.OUTPUT_ESTIMATE:
        return _OUTPUT_ONLY
    return read.read_range or _WHOLE_FILE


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


_NOTE = '<span class="note">{text}</span>'

# What the reads table says when the page was rendered from a tree alone, which
# is every caller that has no store to ask. Not an empty table: a table with no
# rows reads as a session that read nothing, and that is a different fact.
_NO_READS = """<h2 id="{anchor}">Every read</h2>
<p class="lede">No individual reads were passed to this page.</p>""".format(
    anchor=page_anchors.READS)

# The reads table, and the sentence that has to sit above it. The `read` column
# is what qualifies the figure beside it, in the three ways the sentence names,
# so the reader is told once here rather than on every row.
_READS_TABLE = """<h2 id="{anchor}">Every read</h2>
<p class="lede">One row per read, grouped by the agent that made it and in the
order it happened. The <code>read</code> column says how to take the figure
beside it: <code>whole file</code> is that file's whole estimate; a window —
<code>lines 40-99</code>, <code>matching lines only</code> — means less than
that reached the context and the figure is an upper bound rather than what was
spent; and <code>output only</code> means the call named no file, so the figure
is what it printed, which is exactly what reached the context.</p>
<table>
  <thead>
    <tr><th>time</th><th>tool</th><th>file</th><th>read</th><th>tokens</th></tr>
  </thead>
  <tbody>
{{rows}}
  </tbody>
</table>""".format(anchor=page_anchors.READS)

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
      <td>{effort}</td>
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
        <th>files</th><th>model</th><th>effort</th><th>tokens</th>
        <th>context</th></tr>
  </thead>
  <tbody>
{rows}
  </tbody>
</table>
{reads}
</body>
</html>
"""
