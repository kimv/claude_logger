"""How one frame of the session panel is drawn.

session_panel.py owns the pane and the poll; this owns what goes in it. The
split is log_tail.py and log_format.py's, for the same reason: what a thing
looks like is a decision, and a decision buried in a redraw loop is one nobody
finds again.

A frame is the session's agent tree, one line per agent, with the skills that
agent reached for and what it read beside it:

    session 0ccf  notes         142 files    1,605,758 opus
    ├─ 3f2a  greeting            31 files      412,004 sonnet
    │  └─ 9b71                    7 files       88,120 sonnet
    ├─ c04d ?  todo, notes       12 files      31,455+ sonnet
    └─ 7e15                       2 files         null sonnet?

    5 agents · 194 files · 531,579+ sonnet? · 1,605,758 opus · 29Aug26-09:41

The root line is the session, and its numbers are the main thread's own — see
session_tree.py for why those are the same line. The footer is the whole
session, which is a different number and is why both are on the frame at once.

## One token figure per agent, not two

`file_reads` costs every read twice, once per tokenizer, because the estimate
cannot know who will ask. An agent runs one model, so only one of those two
figures is its bill and the other is a number it never paid — printing both
side by side invited exactly the arithmetic that a reader watching a budget
must not do. So each line carries one figure, and the unit word after it names
the family whose column it came from: `sonnet` or `opus`. Which model an agent
ran comes off the `logs` table with the skills — see
notes/features/telemetry/adrs/An agent is costed by the model it ran.md.

The unit word therefore differs from line to line on a mixed frame, which is
what a repeated unit buys that a header could not. The footer follows the same
rule from the other end: it carries a figure for each family present, so a
session that ran one model has one total and a mixed one has two sums over two
disjoint sets of agents — never the same reads twice.

A frame can hold more than one session. When the panel is run with no session
named it draws every recently active one, and they are stacked — a tree each,
a blank line between neighbours, and one footer covering the lot:

    session 0ccf  notes         142 files    1,605,758 opus
    └─ 3f2a  greeting            31 files      412,004 sonnet

    session 91b4                  8 files       74,220 sonnet

    2 sessions · 3 agents · 181 files · 486,224 sonnet · 1,605,758 opus · …

Stacked rather than merged into one tree: the sessions have no common root, so
a single tree over all of them would have to invent one. The number columns are
still measured across the whole frame, because a column that changed width
halfway down is not a column, and the session count only joins the footer when
there is more than one session on it — a panel watching one session keeps
exactly the footer it always had.

Ids are boxed to four characters by log_format.last4, the same rule the log
uses, and each one is an OSC 8 hyperlink to the row for that agent in the page
session_page.py writes. Four characters cannot be pasted anywhere; the link is
what makes them worth printing.

## Where the skills go

Beside the id, inside the label column, rather than in a column of their own.
Three reasons, in order of how much they decided it:

  * A column has to be as wide as its widest cell on every line, and one agent
    that reached for four skills would then indent every number on the frame —
    including the frames where no agent has any skills at all, since the width
    is recomputed each poll and would visibly jump. The numbers are what the
    panel is watched for and they are what must not move.
  * The label column is already the one that gives way when the pane is narrow,
    which is the right priority here too: an id with no skills beside it is
    still a usable line, and a skill list with no id is not.
  * A skill list is ragged by nature — none, one, or four — where the three
    number columns are always exactly three figures. Ragged text reads better
    trailing a label than pretending to be a column.

They are painted yellow, which is the colour log_format already gives every
`Skill Triggered` line, so one colour means one thing across the panel and the
log. Names are comma separated, in the order the agent first reached for each,
and a skill triggered four times is named once — the count is in the log, and
the panel is the glance.

When the label does not fit, the skills are what gets cut, never the id: they
are truncated on their own and the id keeps its colour and its hyperlink. That
is deliberately not what _fit does to a whole label — see _fit_label.

Four marks stand in for something a number cannot say, and all of them are the
project's existing vocabulary rather than new signs:

    ?      this agent's parent could not be resolved, so it is drawn under the
           session rather than where it belongs. Red, because red already means
           "a gap, not an answer" everywhere in this log. Which of the three
           causes it was is on the click-through page: the panel is the glance.
    +      at least this much — some of this agent's reads carried no estimate.
           A NULL is never summed as though it were a zero.
    null   nothing under this agent was measured at all. The same word
           file_read_tail and log_format print for the same absence.
    sonnet?  the same red `?`, on the unit word rather than beside the id: this
           agent never said which model it ran, so the figure is the estimate
           as it was measured and the family beside it is a fallback. Its
           position says which gap it is — the id column marks a lineage, the
           unit column marks a model.

Numbers print in full, with thousands separators, and are never abbreviated to
`1.2M`. The panel exists to be read against a token budget, and `118k` cannot
be compared with 120k.

The clock in the footer is the most recent read, not the wall clock. It is
data, so it changes only when the data does — which is what lets the panel skip
a frame — and it answers the question a wall clock does not: has this session
gone quiet?

Everything is measured on the undecorated text and decorated afterwards.
Cutting a line that already carries escape sequences cuts one of them in half,
and half an escape sequence corrupts every line after it.

Decoration is a switch rather than an assumption. A frame drawn for something
that is not a screen — a pipe, a file — carries no colour and no links at all,
so `session_panel.py <id> | head` reads as text rather than as text with
escapes in it that have to be stripped first.
"""

from collections import namedtuple

import log_format
import model_family
import session_tree
from log_format import (DARK_BROWN, DARK_GREEN, GRAY, GREEN, RED, YELLOW,
                        last4, paint)

# One piece of a line: what it measures as, and what is actually written. The
# two differ by however much colour and hyperlinking was wrapped around it, and
# every width decision is made on `plain`.
Cell = namedtuple("Cell", "plain painted")

# One line's label, in the two parts it is cut in. `identity` is the
# connectors, the boxed id and any `?`, and is the part that carries the
# hyperlink; `skills` is what trails it, and is the part that gives way when
# the label does not fit. Both are Cells.
Label = namedtuple("Label", "identity skills")

# One number column's contents on one line: the figure, and the unit word
# printed after it. Both are Cells, because the unit is not one colour on
# every line — the mark on an unrecorded model is red inside an otherwise grey
# word — and because the width of a column is decided on the plain text of
# both halves.
Figure = namedtuple("Figure", "cell unit")

# The tree connectors, and the fallback for a terminal that cannot encode them.
# A UnicodeEncodeError inside the write would kill the loop, and a panel that
# dies on a locale is worse than one drawn out of dashes.
_BRANCH, _LAST, _THROUGH, _BLANK = "├─ ", "└─ ", "│  ", "   "
_ASCII_BRANCH, _ASCII_LAST, _ASCII_THROUGH = "+- ", "\\- ", "|  "

_ELLIPSIS = "…"
_ASCII_ELLIPSIS = "..."
_MIDDOT = " · "
_ASCII_MIDDOT = " | "

_SESSION_LABEL = "session "
_UNRESOLVED_MARK = " ?"
_MISSING_VALUE = "null"
_AT_LEAST = "+"

# What separates the id from the skills beside it, and the skills from each
# other. Two spaces rather than one, so the gap reads as a break between two
# kinds of thing on a line that has no column rule to do it.
_SKILL_GAP = "  "
_SKILL_SEPARATOR = ", "

# The fewest characters of a skill name worth printing before the ellipsis.
# Below it the list says nothing a reader can act on — `n…` could be `notes` or
# `notebook` — and the space is better spent on the id, so the skills are
# dropped from the line entirely rather than teased.
_MIN_SKILL_NAME = 4

# Two number columns on every line: how many files, and what they cost. The
# unit word after the first is always `files`; after the second it is the
# family of the model that agent ran, so the column says whose number it is
# without a header the panel has nowhere to put.
_FILES = "files"
_COLUMN_COUNT = 2
_GUTTER = "    "

# What marks a token figure whose model was never recorded. The figure is the
# sonnet estimate — see model_family — and this says the family is a fallback
# rather than a fact. Red and `?`, which is what a gap already looks like
# everywhere else in this log.
_UNRECORDED_MARK = "?"

# Never narrower than this, however narrow the pane: below it the label column
# holds nothing but a connector, and the frame stops saying anything at all.
_MIN_LABEL_WIDTH = 12

# What OSC 8 will carry. VTE drops a link whose URI is longer than the first
# outright rather than truncating it, and ignores an id longer than the second;
# a file:// path plus a UUID is nowhere near either, so these are a guard
# against a surprise rather than an expected case.
_URI_LIMIT = 2083
_ID_LIMIT = 250

_MORE = "{} more agent{}"

# The blank line between two stacked sessions. A sentinel rather than a row of
# empty cells, because a row goes through _line, and _line prints the unit
# words after every figure — so an "empty" row would draw a bare `files
# sonnet` where the gap should be.
_SEPARATOR = None


def hyperlink(text, url, link_id):
    """Wrap text in an OSC 8 hyperlink, so a click on it opens the URL.

    Three details make this work rather than nearly work.

    The `id=` parameter carries the agent's full id. Without one, VTE invents a
    fresh id every time the sequence is written, so the underline that appears
    under a link on hover would break apart on every redraw — once a second.
    With a stable id, every cell of one agent's link highlights together and
    survives the frame being repainted.

    The link is closed explicitly, with the empty `ESC ] 8 ; ; ST`. An SGR
    reset does not close it: VTE clears the hyperlink attribute in only three
    places and none of them is a colour change, so a link left open makes every
    glyph after it — connectors, numbers, the footer — clickable to the last
    id. That is also why paint() goes inside this and never around it.

    Both sequences end with ST rather than BEL, which is what the spec asks
    for.
    """
    if len(url) > _URI_LIMIT or len(link_id) > _ID_LIMIT:
        return text
    return "\033]8;id={};{}\033\\{}\033]8;;\033\\".format(link_id, url, text)


class _Style:
    """Whether a frame is being drawn for a screen, and so whether to paint it.

    One object rather than a flag passed down five call sites, so that "this
    frame is plain" is stated once and every piece of it agrees.
    """

    def __init__(self, decorated=True):
        self.decorated = decorated

    def paint(self, text, color):
        return paint(text, color) if self.decorated else text


_PLAIN = _Style(decorated=False)
_PAINTED = _Style(decorated=True)


def number(value, unmeasured, style=_PAINTED):
    """A token total as it prints: the figure, `null`, or the figure and a `+`.

    Returns a Cell, because the parts are painted differently: the figure is
    the content and takes the terminal's own colour, while `+` and `null` are
    both statements about what is missing and are grey, like every other gap in
    this log.
    """
    if value is None:
        return Cell(_MISSING_VALUE, style.paint(_MISSING_VALUE, GRAY))
    figure = "{:,}".format(value)
    if not unmeasured:
        return Cell(figure, figure)
    return Cell(figure + _AT_LEAST, figure + style.paint(_AT_LEAST, GRAY))


def frame(tree, width, height, url_for=None, unicode_safe=True,
          decorated=True):
    """One session's frame, as the lines to write. Never wider or taller than
    asked.

    url_for is a callable turning an agent id into a URL, or None for a frame
    with no links in it — which is what a pipe gets, and what --hyperlink never
    asks for. Keeping it a callable is what leaves this module ignorant of
    where the page lives.

    unicode_safe is False when stdout cannot encode the box drawing characters.
    decorated is False for output that is not a screen.

    One session is the ordinary case and keeps its own entry point, but it is
    drawn by frames() below rather than by a second copy of the same steps.
    """
    return frames([(tree, url_for)], width, height,
                  unicode_safe=unicode_safe, decorated=decorated)


def frames(trees, width, height, unicode_safe=True, decorated=True):
    """Several sessions in one frame: a tree each, stacked, under one footer.

    `trees` is [(Tree, url_for)] in drawing order — a url_for per session
    rather than one for the frame, because each session has a page of its own
    and an agent id is only unique inside the session that spawned it.

    The widths are measured across every row on the frame, so the figures line
    up from the first session to the last. The footer is every tree summed,
    which is the number a person watching several sessions is watching for.

    No trees at all is a footer and nothing else. The caller decides whether
    that is worth drawing — session_panel.py prints a line saying why the frame
    is empty instead.
    """
    marks = _Marks(unicode_safe)
    style = _PAINTED if decorated else _PLAIN
    rows = _stacked(trees, marks, style)
    label_width, columns = _widths(
        [row for row in rows if row is not _SEPARATOR], width)
    lines = ["" if row is _SEPARATOR
             else _line(row, label_width, columns, marks, style)
             for row in rows]
    footer = _footer([tree for tree, _ in trees], marks, width, style)
    return _fit_height(lines, footer, height, marks, style)


def _stacked(trees, marks, style):
    """Every tree's rows in order, with a blank line between neighbours.

    Between and not after, so a single session's frame is byte for byte the one
    it was before this could draw two.
    """
    stacked = []
    for tree, url_for in trees:
        if stacked:
            stacked.append(_SEPARATOR)
        stacked.extend(_rows(tree, marks, url_for, style))
    return stacked


class _Marks:
    """The characters a frame is drawn from, in whichever set will encode."""

    def __init__(self, unicode_safe):
        self.branch = _BRANCH if unicode_safe else _ASCII_BRANCH
        self.last = _LAST if unicode_safe else _ASCII_LAST
        self.through = _THROUGH if unicode_safe else _ASCII_THROUGH
        self.blank = _BLANK
        self.ellipsis = _ELLIPSIS if unicode_safe else _ASCII_ELLIPSIS
        self.separator = _MIDDOT if unicode_safe else _ASCII_MIDDOT


def _rows(tree, marks, url_for, style):
    """Every line's cells: the session, then each agent, in drawing order.

    Each row is (Label, [number Cells]). The tree's shape is baked into the
    label here rather than carried alongside it, because a connector is text on
    the line like everything else once it has been decided.
    """
    rows = [(_session_label(tree, url_for, style),
             _numbers(tree.main, tree.main_model, style))]
    flattened = session_tree.flatten(tree)
    for index, (_, node) in enumerate(flattened):
        rows.append((_agent_label(node, _prefix(flattened, index, marks),
                                  url_for, style),
                     _numbers(node.totals, node.model, style)))
    return rows


def _prefix(flattened, index, marks):
    """The connectors leading to this line, from its depth and its siblings.

    A line is the last of its siblings when nothing after it sits at the same
    depth before something shallower appears; every ancestor draws a `│` past
    this line unless that ancestor was itself last. Both are read off the
    flattened list rather than off the tree, because the list is the drawing
    order and the question is about what is drawn above and below.
    """
    depth, _ = flattened[index]
    parts = []
    for level in range(depth):
        parts.append(marks.blank if _is_last(flattened, index, level)
                     else marks.through)
    return "".join(parts) + (marks.last if _is_last(flattened, index, depth)
                             else marks.branch)


def _is_last(flattened, index, level):
    """Whether the branch at `level` has nothing left below this line."""
    for depth, _ in flattened[index + 1:]:
        if depth == level:
            return False
        if depth < level:
            return True
    return True


def _session_label(tree, url_for, style):
    text = _SESSION_LABEL + last4(tree.session_id)
    identity = _linked(Cell(text, style.paint(text, GREEN)), tree.session_id,
                       url_for, session=True)
    return Label(identity=identity, skills=_skills(tree.main_skills, style))


def _agent_label(node, prefix, url_for, style):
    boxed = last4(node.agent_id)
    text = prefix + boxed
    painted = style.paint(prefix, DARK_BROWN) + style.paint(boxed, DARK_GREEN)
    if node.unresolved:
        text += _UNRESOLVED_MARK
        painted += style.paint(_UNRESOLVED_MARK, RED)
    identity = _linked(Cell(text, painted), node.agent_id, url_for)
    return Label(identity=identity, skills=_skills(node.skills, style))


def _skills(names, style):
    """The skills an agent reached for, as the text trailing its id.

    An empty Cell when it reached for none, so a line with no skills is a line
    with nothing extra on it rather than one carrying a placeholder — there is
    no gap to report here. Not reaching for a skill is the ordinary case, and
    the panel is already full of marks for things that are missing.

    Outside the hyperlink the identity carries, on purpose: a click on the id
    goes to that agent's row, and a run of skill names is not part of the
    target a person is aiming at.
    """
    if not names:
        return Cell("", "")
    text = _SKILL_GAP + _SKILL_SEPARATOR.join(names)
    return Cell(text, style.paint(text, YELLOW))


def _linked(cell, agent_id, url_for, session=False):
    """The label, made clickable — the whole cell, connectors and all.

    The connectors are inside the link on purpose: a four character target is
    hard to hit, and the run of `├─ ` in front of it is dead space that belongs
    to the same agent anyway.
    """
    if url_for is None:
        return cell
    url = url_for(None if session else agent_id)
    if url is None:
        return cell
    return cell._replace(
        painted=hyperlink(cell.painted, url,
                          agent_id if agent_id else "session"))


def _numbers(totals, model, style):
    """The two figures for one agent, or two fillers when it read nothing.

    One token figure rather than two: the reads are the same reads either way,
    and costing them under both models puts a number on the line that no agent
    ever paid. `model` says which of the two estimates is this one's, and the
    unit word beside the figure names it — see
    notes/features/telemetry/adrs/An agent is costed by the model it ran.md.

    A synthesised agent — one named as a parent that read nothing itself — has
    no totals at all, which is not the same as totals that came to zero, and
    prints as the same `null` a missing estimate does.
    """
    family = model_family.of(model)
    units = [_unit(_FILES, style), _token_unit(family, style)]
    if totals is None:
        blank = Cell(_MISSING_VALUE, style.paint(_MISSING_VALUE, GRAY))
        return [Figure(blank, unit) for unit in units]
    files = "{:,}".format(totals.files)
    tokens = number(model_family.tokens(totals, family), totals.unmeasured,
                    style)
    return [Figure(Cell(files, files), units[0]), Figure(tokens, units[1])]


def _unit(word, style):
    """A unit word, grey like every other label on the frame."""
    return Cell(word, style.paint(word, GRAY))


def _token_unit(family, style):
    """The word after the token figure: which model's estimate this is.

    An agent that never said what it ran gets the sonnet word and a red `?`.
    The figure under it is real — it is what the estimate measured, before
    opus's constant — so the honest thing is to print it and say the family is
    a fallback, rather than to blank a number that was measured or to pick one
    of the two silently.
    """
    if family == model_family.UNKNOWN:
        return Cell(model_family.SONNET + _UNRECORDED_MARK,
                    style.paint(model_family.SONNET, GRAY)
                    + style.paint(_UNRECORDED_MARK, RED))
    return _unit(family, style)


def _widths(rows, width):
    """(label column width, [number column widths]), inside `width`.

    The number columns are as wide as their widest figure: a figure that
    wrapped or was cut would be a wrong number rather than a shortened one. The
    label column takes whatever is left, and is what gets cut first when the
    pane is narrow — a connector and an id lose their tail and stay readable.

    Below the width where even that leaves nothing, whole columns go instead,
    from the right: the token figure goes before the file count, which is the
    last thing worth keeping. Dropping a column is honest in a way squeezing
    one is not — a missing column is visibly missing, where a number cut to
    four digits looks like a number.

    Measured over every row of the frame, which on a multi-session frame is
    every session's rows. A width recomputed per session would step in and out
    down the frame, and two figures that cannot be compared by eye are worth
    less than the few columns the widest one costs.

    The unit words are measured the same way. They vary by line now that each
    names the model its agent ran, and taking the widest is what keeps a frame
    holding both `sonnet` and `opus` inside the width it was given.

    No rows at all — a frame with no sessions on it — is zero-wide columns
    rather than an error, so an empty frame is still a footer and not a
    traceback.
    """
    columns = [_widest(rows, index, lambda figure: figure.cell)
               for index in range(_COLUMN_COUNT)]
    units = [_widest(rows, index, lambda figure: figure.unit)
             for index in range(_COLUMN_COUNT)]
    while columns and _fixed_width(columns, units) + _MIN_LABEL_WIDTH > width:
        columns.pop()
        units.pop()
    return (max(_MIN_LABEL_WIDTH, width - _fixed_width(columns, units)),
            columns)


def _widest(rows, index, part):
    """The widest one column's figures or units measure across the frame."""
    return max((len(part(row[1][index]).plain) for row in rows), default=0)


def _fixed_width(columns, units):
    """What the number columns and their units take, gutters included."""
    return sum(size + unit + 1 + len(_GUTTER)
               for size, unit in zip(columns, units))


def _line(row, label_width, columns, marks, style):
    """One agent's line: the label, then the two figures with their units.

    The units repeat on every line rather than sitting in a header, because a
    panel has no header row that stays put while it is redrawn, and a column of
    bare numbers whose meaning is off the top of the pane is worse than the
    seven characters it saves. Repeating them is also what lets the token unit
    differ from line to line, which is how a mixed frame says which agent ran
    which model without a column of its own.

    The unit is not padded to the column's width. It is the last thing on the
    line, so a shorter word costs the line nothing and the figures — which are
    padded — still line up.
    """
    label, numbers = row
    fitted = _fit_label(label, label_width, marks, style)
    parts = [fitted.painted, " " * (label_width - len(fitted.plain))]
    for size, figure in zip(columns, numbers):
        parts.append(_GUTTER)
        parts.append(" " * (size - len(figure.cell.plain)))
        parts.append(figure.cell.painted)
        parts.append(" " + figure.unit.painted)
    return "".join(parts).rstrip()


def _fit_label(label, width, marks, style):
    """The id and its skills as one cell, cut to `width` from the skills end.

    _fit cuts a cell by dropping its decoration, because it cannot know whether
    the cut fell inside an escape sequence. That is the right answer for one
    opaque string and the wrong one here: it would take the hyperlink off the
    id — the thing the truncated id exists to carry — the moment an agent
    reached for one skill too many for the pane.

    So the two parts are cut separately. The identity is never cut while the
    skills have anything left to give: the skills are truncated on their own,
    and their cut text is repainted rather than handed to _fit's plain
    fallback, because a list of skill names holds no escape sequences to cut in
    half. Only when even the bare identity does not fit does this fall back to
    _fit, which is the case that colour is worth losing for.
    """
    whole = Cell(label.identity.plain + label.skills.plain,
                 label.identity.painted + label.skills.painted)
    if len(whole.plain) <= width:
        return whole
    room = width - len(label.identity.plain)
    floor = len(_SKILL_GAP) + _MIN_SKILL_NAME + len(marks.ellipsis)
    if not label.skills.plain or room < floor:
        return _fit(label.identity, width, marks)
    cut = _fit(Cell(label.skills.plain, label.skills.plain), room, marks).plain
    return Cell(label.identity.plain + cut,
                label.identity.painted + style.paint(cut, YELLOW))


def _fit(cell, width, marks):
    """A cell cut to `width`, measured and cut on its undecorated text.

    A cell that fits is returned untouched, decoration and all. One that does
    not is returned as plain text: the cut falls somewhere inside the painted
    string, and there is no way to know it did not fall inside an escape
    sequence. A cut line losing its colour is a cosmetic loss; a cut escape
    sequence corrupts the rest of the pane.
    """
    if len(cell.plain) <= width:
        return cell
    if width <= len(marks.ellipsis):
        return Cell(cell.plain[:width], cell.plain[:width])
    cut = cell.plain[:width - len(marks.ellipsis)] + marks.ellipsis
    return Cell(cut, cut)


def _footer(trees, marks, width, style):
    """Everything on the frame, on one line: how many agents, and what they cost.

    No skill count here, though it would fit the shape of the line. The footer
    is already 74 characters with realistic numbers, and another field pushes
    the clock off the end of an 80 column pane — where the clock is the one
    thing on the footer that answers a question nothing else does, whether the
    session has gone quiet. The session's distinct skills are on the click
    through page instead, on its `whole session` row.

    A session count leads the line only when the frame holds other than one
    session. It is the field that says a number covers several sessions rather
    than one, and it costs the same characters the paragraph above declined to
    spend — so the single-session panel, which is the ordinary case and the one
    that has to fit 80 columns, does not pay for it. A frame that already
    spends its width on several sessions has already accepted the trade, and
    _fit cuts the clock off the end rather than wrapping if it comes to that.
    """
    totals = session_tree.combined_totals(trees)
    fields = []
    if len(trees) != 1:
        fields.append("{:,} session{}".format(len(trees), _plural(len(trees))))
    fields.extend([
        "{:,} agent{}".format(totals.agents, _plural(totals.agents)),
        "{:,} files".format(totals.files),
    ])
    fields.extend(_token_fields(totals))
    if totals.last_read_at is not None:
        fields.append(log_format.format_time(totals.last_read_at))
    text = marks.separator.join(fields)
    return style.paint(_fit(Cell(text, text), width, marks).plain, GRAY)


def _token_fields(totals):
    """One figure per estimate the frame's agents actually used.

    A frame whose agents all ran one family carries one figure, which is the
    whole point of the column above it: the same reads are never costed twice.
    A mixed frame carries both, and they are two sums over two disjoint sets of
    agents rather than one set of reads counted two ways — so the two do not
    add up to anything and are not meant to.

    `sonnet?` when some agent on the frame never said what it ran. Its reads
    are in the sonnet sum, because that is the figure the estimate measured,
    and the mark is what keeps the total from reading as certain. Grey like the
    rest of the footer rather than red like the mark on a line: the footer is
    painted as one thing, and the line above it is where a reader finds out
    which agent it was.

    Each figure carries its own family's unmeasured count rather than the
    session's, so a `+` appears over the reads it is actually about — an
    unmeasured sonnet read says nothing about whether the opus total is whole.

    Nothing at all when there are no agents. A frame with no sessions on it has
    no families, and `0 agents · 0 files` says everything a `null sonnet` would
    have.
    """
    fields = []
    unrecorded = model_family.UNKNOWN in totals.families
    if unrecorded or model_family.SONNET in totals.families:
        fields.append("{} {}{}".format(
            number(totals.sonnet.tokens, totals.sonnet.unmeasured).plain,
            model_family.SONNET, _UNRECORDED_MARK if unrecorded else ""))
    if model_family.OPUS in totals.families:
        fields.append("{} {}".format(
            number(totals.opus.tokens, totals.opus.unmeasured).plain,
            model_family.OPUS))
    return fields


def _fit_height(lines, footer, height, marks, style):
    """The frame cut to `height`, keeping the footer and saying what was lost.

    The footer is kept whatever else goes: it is the total the panel is watched
    for, and it is one line. The agents that did not fit are counted rather
    than silently dropped — a panel that quietly shows five of fifty agents
    reads exactly like a session that spawned five.

    The blank lines between stacked sessions are not counted among them. They
    are spacing rather than content, and a frame reporting "3 more agents" when
    one of the three was a gap would be wrong about the only number on that
    line. A cut landing just after one of those blanks drops it as well, so the
    count never trails a gap that separates it from nothing.
    """
    blank_and_footer = 2
    room = height - blank_and_footer
    if room < 1:
        return [footer][:max(height, 0)]
    if len(lines) <= room:
        return lines + ["", footer]
    dropped = sum(1 for line in lines[room - 1:] if line)
    more = _MORE.format(dropped, _plural(dropped))
    return (_without_trailing_blank(lines[:room - 1])
            + [style.paint(marks.ellipsis + " " + more, GRAY), "", footer])


def _without_trailing_blank(lines):
    """The kept lines, with a separator left dangling by the cut removed."""
    return lines[:-1] if lines and not lines[-1] else lines


def _plural(count):
    return "" if count == 1 else "s"
