"""The click-through page: what one session's agents read, file by file.

The panel prints an id boxed to four characters; this is the page behind it,
one section per agent naming its full id, the context either side of each
compaction it went through, and every read it made with the part of the file
that was asked for and what it cost, dearest read first. Derived entirely
from one tick, so a count and the rows under it can never disagree;
notes/features/telemetry/adrs/truncatedIdLinks.md.
"""

import html
import os
import pathlib
from collections import namedtuple

from panel import clock, cost, model_family, tree as tree_module
from panel.repository.file_read_repository import OUTPUT_ESTIMATE
from panel.values import MAIN_AGENT_ID, UNKNOWN_AGENT_NAME

REFRESH_SECONDS = 5
MAIN_ANCHOR = "main"

_FILE_NAME = "session-{}.html"
_UNNAMED = "unnamed"

_MEASURED, _UNMEASURED = 0, 1

_MISSING = "null"
_AT_LEAST = "+"
_WHOLE_FILE = "whole file"
_OUTPUT_ONLY = "output only"
_PRINTED = "{} \u00b7 output"
_DROPPED = "{} \u00b7 dropped"
_OUTPUT_LABEL = "{} output"
_NO_READS = "This agent logged no reads."

Row = namedtuple("Row", "anchor agent_id key name context files tokens "
                        "unmeasured family model effort placement")


def path_for(directory, session_id):
    """The page file for one session, inside `directory` whatever the id says.

    The id reaches this from argv, so it is reduced to characters that cannot
    traverse a path and the result is checked to still sit where it was meant
    to rather than trusted to.
    """
    folder = pathlib.Path(directory).resolve()
    resolved = (folder / _FILE_NAME.format(_safe_name(session_id))).resolve()
    if resolved.parent != folder:
        raise ValueError("session id escapes {}".format(folder))
    return str(resolved)


def _safe_name(session_id):
    """A session id reduced to the characters a file name may carry."""
    kept = "".join(character for character in session_id
                   if character.isalnum() or character in "-_")
    return kept or _UNNAMED


def write(path, tree, reads=(), kept_from=None, compactions=()):
    """The page for one tick, replacing whatever was there in one step.

    Written to a temporary name beside it and `os.replace`d, so a browser
    reading it mid-write gets the old page or the new one, never half of each;
    the name carries this process's id, so two panels watching one database
    never write through each other's file.
    """
    temporary = "{}.{}.tmp".format(path, os.getpid())
    with open(temporary, "w", encoding="utf-8") as handle:
        handle.write(render(tree, reads, kept_from, compactions))
    os.replace(temporary, path)


def render(tree, reads=(), kept_from=None, compactions=()):
    """The whole page as one string, for the tick `tree`, `reads` and
    `compactions` describe.

    Every read the session ever made is listed, those the compaction at
    `kept_from` dropped among them, marked rather than left out: the summary
    above them counts what survived, and this page is where what a session
    actually spent is still written down
    (notes/features/telemetry/adrs/cutAtTheCompaction.md).
    """
    grouped = reads_by_agent(reads)
    compacted = _compactions_by_agent(compactions)
    sections = "\n".join(_section(row, grouped.get(row.key, ()), kept_from,
                                  compacted.get(row.key, ()))
                         for row in rows(tree))
    return _DOCUMENT.format(title=html.escape(_title(tree)),
                            refresh=REFRESH_SECONDS, style=_STYLE,
                            heading=html.escape(_title(tree)),
                            sections=sections)


def rows(tree):
    """The session's own row, then one per agent in the panel's drawing order."""
    return [_session_row(tree)] + [_agent_row(node)
                                   for _, node in tree_module.flatten(tree)]


def reads_by_agent(reads):
    """{agent id: its reads, dearest first}, the flat tick list grouped once."""
    grouped = {}
    for read in reads:
        grouped.setdefault(read.agent_id, []).append(read)
    return {agent_id: sorted(made, key=_by_chars)
            for agent_id, made in grouped.items()}


def _compactions_by_agent(compactions):
    """{agent id: its compactions, oldest first}, the tick's list grouped
    once in the order it was read."""
    grouped = {}
    for compaction in compactions:
        grouped.setdefault(compaction.agent_id, []).append(compaction)
    return grouped


def _by_chars(read):
    """A read's rank: the characters it cost, largest first, an unmeasured read
    last and the order it was logged in breaking every tie. The token figure
    the row prints is those characters through one constant, so ranking on the
    measurement and ranking on the printed figure are the same order."""
    if read.chars is None:
        return (_UNMEASURED, 0)
    return (_MEASURED, -read.chars)


def anchor(agent_id):
    """The fragment naming one agent's section; the main thread's stored id
    carries spaces, so it gets a fixed word rather than an escaped one."""
    if agent_id == MAIN_AGENT_ID:
        return MAIN_ANCHOR
    return "".join(character for character in agent_id
                   if character.isalnum() or character in "-_")


def _session_row(tree):
    """The session line's own row: the main thread's numbers shown under the
    session id, whose tail is what the panel's session line shows, while its
    reads are still stored under the main thread's own id."""
    files, tokens, unmeasured = _figures(tree.main, tree.main_model)
    return Row(anchor=MAIN_ANCHOR, agent_id=tree.session_id,
               key=MAIN_AGENT_ID, name=_name(tree.session_name),
               context=tree.main_context, files=files, tokens=tokens,
               unmeasured=unmeasured,
               family=model_family.of(tree.main_model),
               model=tree.main_model, effort=tree.main_effort, placement="")


def _agent_row(node):
    files, tokens, unmeasured = _figures(node.totals, node.model)
    return Row(anchor=anchor(node.agent_id), agent_id=node.agent_id,
               key=node.agent_id, name=_name(node.name), context=node.context,
               files=files, tokens=tokens, unmeasured=unmeasured,
               family=model_family.of(node.model), model=node.model,
               effort=node.effort, placement=_placement(node))


def _placement(node):
    """The sentence behind a red `?`: the parent value the rows stored, which
    names the cause the frame only marks
    (notes/features/telemetry/adrs/orphanAgentPlacement.md); nothing for an
    agent that hangs where its rows said."""
    if not node.unresolved:
        return ""
    return _PLACEMENT.format(
        parent=html.escape(_stored(node.claimed_parent)))


def _stored(value):
    """A column's value as the table holds it, markers spelled out in full
    and a NULL as `null`."""
    return _MISSING if value is None else str(value)


def _figures(totals, model):
    """(files read, tokens they cost, how many were never measured) for one
    agent, each None where nothing was recorded rather than zero."""
    figure = cost.of_agent(totals, model)
    if figure is None:
        return None, None, 0
    return totals.files, figure.tokens, figure.unmeasured


def _name(name):
    """An agent's name, or nothing for a NULL and for the unknown marker
    alike — the page says the name is absent by leaving it out."""
    return "" if not name or name == UNKNOWN_AGENT_NAME else name


def _section(row, reads, kept_from=None, compactions=()):
    """One agent: its full id and summary, the context either side of each
    compaction it went through, then every read it made."""
    return _SECTION.format(
        anchor=html.escape(row.anchor), agent_id=html.escape(row.agent_id),
        name=_name_html(row.name), context=_number(row.context),
        files=_number(row.files),
        tokens=_number(row.tokens, row.unmeasured),
        model=html.escape(_stored(row.model)),
        effort=html.escape(_stored(row.effort)),
        compactions=_compactions_html(compactions), placement=row.placement,
        reads=_reads_html(reads, row.family, kept_from))


def _name_html(name):
    return "" if not name else _NAME.format(name=html.escape(name))


def _compactions_html(compactions):
    """One line per compaction, oldest first, then the sentence saying what
    its two figures are; nothing for an agent that never compacted
    (notes/features/telemetry/adrs/compactionsInOwnTable.md)."""
    if not compactions:
        return ""
    lines = "".join(_COMPACTION.format(
        at=html.escape(clock.footer_clock(compaction.at)),
        before=_number(compaction.context_before),
        after=_number(compaction.context_after))
        for compaction in compactions)
    return lines + _COMPACTION_LEGEND


def _reads_html(reads, family, kept_from=None):
    """The read rows for one agent under the sentences qualifying them, or a
    line saying the agent made none."""
    if not reads:
        return _EMPTY.format(message=_NO_READS)
    flags = tuple(_was_dropped(read, kept_from) for read in reads)
    rows = "\n".join(_read_row(read, family, dropped)
                     for read, dropped in zip(reads, flags))
    return _LEGEND + _dropped_legend(any(flags)) + _TABLE.format(rows=rows)


def _dropped_legend(any_dropped):
    """The sentence explaining the dropped rows, on a section holding some:
    the cut is the session's, but the sentence is about this one table."""
    return _DROPPED_LEGEND if any_dropped else ""


def _read_row(read, family, dropped=False):
    """One read: what was read, which part of it, and what that cost on the
    family the agent's model bills, which is the family its section totals."""
    return _READ.format(
        row_class=_DROPPED_CLASS if dropped else "",
        file=html.escape(_read_label(read)),
        window=html.escape(_window_label(read, dropped)),
        chars=_number(read.chars),
        tokens=_number(model_family.tokens(read.chars, family)))


def _was_dropped(read, kept_from):
    """Whether the session's last compaction took this read out of the
    context the summary above it counts."""
    return (kept_from is not None and read.at is not None
            and read.at < kept_from)


def _window_label(read, dropped):
    """Which part of the file the figure covers, said in words when the
    compaction dropped it, so the page states it rather than only dimming it."""
    window = _read_window(read)
    return _DROPPED.format(window) if dropped else window


def _read_window(read):
    """Which part of the file the figure covers, marked where it counted what
    a command printed rather than the file's own content — and standing in for
    the part where the command named none;
    notes/features/telemetry/adrs/measureWhatReachedContext.md."""
    if read.estimate_of != OUTPUT_ESTIMATE:
        return read.read_range or _WHOLE_FILE
    return _PRINTED.format(read.read_range) if read.read_range else _OUTPUT_ONLY


def _read_label(read):
    """What a read names, or the tool whose output was measured instead when
    it named no file;
    notes/features/telemetry/adrs/measureWhatReachedContext.md."""
    if read.file_path:
        return read.file_path
    return _OUTPUT_LABEL.format(read.tool_name or "")


def _number(value, unmeasured=0):
    """A figure grouped for reading, `null` where nothing was measured and
    `+` where some of what it covers was not."""
    if value is None:
        return _MISSING
    return "{:,}".format(value) + (_AT_LEAST if unmeasured else "")


def _title(tree):
    """The session's full id and its name, with no word in front of either."""
    name = _name(tree.session_name)
    return tree.session_id + (" · " + name if name else "")


_STYLE = """
:root { color-scheme: dark light; }
body { background: #14161a; color: #d7dbe0; margin: 0 auto; padding: 2rem;
       max-width: 70rem; font: 14px/1.5 ui-monospace, SFMono-Regular, monospace; }
h1 { font-size: 1.1rem; font-weight: 600; color: #7ee08a; margin: 0 0 1.5rem; }
section { border-top: 1px solid #2a2f37; padding: 1.2rem 0; }
h2 { font-size: 1rem; font-weight: 600; margin: 0 0 .4rem; color: #9fd6a8; }
h2 .name { color: #8a929e; font-weight: 400; }
.summary { color: #8a929e; margin: 0 0 .8rem; }
.summary b { color: #d7dbe0; font-weight: 600; }
table { border-collapse: collapse; width: 100%; }
th, td { text-align: left; padding: .25rem .8rem .25rem 0;
         border-bottom: 1px solid #21252c; vertical-align: top; }
th { color: #6f7783; font-weight: 400; }
td.figure, th.figure { text-align: right; font-variant-numeric: tabular-nums; }
td.file { word-break: break-all; }
.legend { color: #6f7783; margin: 0 0 .5rem; }
.legend b { color: #8a929e; font-weight: 400; }
tr.dropped td { color: #5b626c; }
.empty { color: #6f7783; }
"""

_DOCUMENT = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<script>setTimeout(function () {{ location.reload(); }}, {refresh}000);</script>
<title>{title}</title><style>{style}</style></head>
<body><h1>{heading}</h1>
{sections}
</body></html>
"""

_SECTION = """<section id="{anchor}">
<h2>{agent_id}{name}</h2>
<p class="summary"><b>{files}</b> files · <b>{tokens}</b> tokens ·
<b>{context}</b> context · model <b>{model}</b> · effort <b>{effort}</b></p>
{compactions}{placement}{reads}
</section>"""

_NAME = " <span class=\"name\">{name}</span>"

_COMPACTION = ("<p class=\"summary\">compacted <b>{at}</b> · context "
               "<b>{before}</b> -&gt; <b>{after}</b></p>\n")

_COMPACTION_LEGEND = ("<p class=\"legend\">The figure before the arrow is "
                      "Claude Code's own count of the context it compacted, "
                      "which includes whatever arrived after the last call "
                      "measured it; the figure after the arrow is the prompt "
                      "of the first call made after the compaction, measured "
                      "the way the context figure above is.</p>\n")

_PLACEMENT = ("<p class=\"legend\">Drawn under the session with a red "
              "<b>?</b>: no parent could be placed for it, and its rows store "
              "the parent as <b>{parent}</b>.</p>\n")

_TABLE = """<table>
<thead><tr><th>file</th><th>read</th>
<th class="figure">chars</th><th class="figure">tokens</th></tr></thead>
<tbody>
{rows}
</tbody></table>"""

_READ = ("<tr{row_class}><td class=\"file\">{file}</td><td>{window}</td>"
         "<td class=\"figure\">{chars}</td>"
         "<td class=\"figure\">{tokens}</td></tr>")

_DROPPED_CLASS = " class=\"dropped\""

_DROPPED_LEGEND = ("<p class=\"legend\">A row marked <b>· dropped</b> is "
                   "a read this session's last compaction threw away: it is "
                   "no longer in the context, so the summary above does not "
                   "count it, and it is still listed because this page is "
                   "where what the session actually spent is written "
                   "down.</p>")

_EMPTY = "<p class=\"empty\">{message}</p>"

_LEGEND = ("<p class=\"legend\">A figure is what the read put into the "
           "context, not the size of the file it came from: a row naming a "
           "window cost that window. <b>\u00b7 output</b> marks a figure "
           "counted from what a command printed rather than a file's own "
           "content, and <b>output only</b> is one whose command named no "
           "part of a file.</p>")
