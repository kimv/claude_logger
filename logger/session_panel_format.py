"""How one frame of the session panel is drawn.

session_panel.py owns the pane and the poll; this owns what goes in it. The
split is log_tail.py and log_format.py's, for the same reason: what a thing
looks like is a decision, and a decision buried in a redraw loop is one nobody
finds again.

A frame is the session's agent tree, one line per agent, each naming what it
read, with the skills that agent reached for on the line under it:

    session 0ccf/logger session   142 files  1,605,758 opus/xhigh   383,412 ctx
      notes
    ├─ 3f2a/Explore                31 files    412,004 haiku/none    184,650 ctx
    │    greeting
    │  └─ 9b71                      7 files     88,120 sonnet/low     16,284 ctx
    ├─ c04d/general-purpose ?      12 files    31,455+ sonnet/high      null ctx
    │    todo, notes
    └─ 7e15                         2 files       null sonnet?           null ctx

    5 agents · 194 files · 531,579+ sonnet? · 1,605,758 opus · 29Aug26-09:41

The root line is the session, and its numbers are the main thread's own — see
session_tree.py for why those are the same line. The footer is the whole
session, which is a different number and is why both are on the frame at once.

## The third column is not the second one again

`ctx` is how full that agent's context was when it was last measured, and it is
the only figure on the frame that was recorded rather than estimated: the hook
reads it off the `usage` block of the agent's own last turn, where the token
column beside it is characters over a constant. The two sit next to each other
and must not be compared, subtracted or added.

They measure different things. The token figure is what *reading files* cost
this agent, counted over whole files, and it only ever grows. `ctx` is the
whole prompt that was last sent — the system prompt, the conversation, the tool
results, everything — and it falls when the window is compacted. An agent can
easily show a token figure larger than its context, which is not a
contradiction: it has read more than it is still carrying.

`ctx` is the figure the budget is read against, which is why it prints in full
like the others. A `null` means nothing has measured this agent yet: its first
turn is not on disk, or Claude Code started it internally and gave it no
transcript of its own to read.

There is no context figure in the footer, and that is deliberate. Contexts do
not add up — every agent has a window of its own, and a sum of several is a
number nobody ever paid — which is the argument the section below makes for one
token figure per line, one level up. The session line carries the main thread's
own, which is the window a person watching a budget is watching.

## One token figure per agent, not two

`file_reads` costs every read twice, once per tokenizer, because the estimate
cannot know who will ask. An agent runs one model, so only one of those two
figures is its bill and the other is a number it never paid — printing both
side by side invited exactly the arithmetic that a reader watching a budget
must not do. So each line carries one figure, and the unit word after it names
the model that agent ran and the effort it ran at: `haiku/none`, `sonnet/low`,
`opus/xhigh`. Which model that was comes off the `logs` table with the skills —
see notes/features/telemetry/adrs/costedByModelRan.md — and the effort is the
other column notes/features/logger/adrs/modelEffortColumns.md put beside it, in
the `model/effort` pair the log line already prints.

An agent nothing has observed an effort for prints the model word alone rather
than a marker after the slash. That is the one place the panel drops a gap
instead of naming it, and _with_effort has the reasoning.

The word is the model rather than the column the figure came from, and the two
are not the same: haiku, sonnet and fable are all costed on one column, so a
line naming the column told three agents out of four they had run sonnet.

The unit word therefore differs from line to line on a mixed frame, which is
what a repeated unit buys that a header could not. The footer follows the same
rule from the other end, but not with the same word: it carries a figure for
each *column* present, so a session that ran one model has one total and a
mixed one has two sums over two disjoint sets of agents — never the same reads
twice. A sum has no model to name, and `sonnet` in the footer is the column
that measured the haiku line above it.

A frame can hold more than one session. When the panel is run with no session
named it draws every recently active one, and they are stacked — a tree each,
a blank line between neighbours, and one footer covering the lot:

    session 0ccf/logger session   142 files  1,605,758 opus/xhigh
      notes
    └─ 3f2a/Explore                31 files    412,004 sonnet/low
         greeting

    session 91b4                    8 files     74,220 sonnet/medium

    2 sessions · 3 agents · 181 files · 486,224 sonnet · 1,605,758 opus · …

Stacked rather than merged into one tree: the sessions have no common root, so
a single tree over all of them would have to invent one. The number columns are
still measured across the whole frame, because a column that changed width
halfway down is not a column, and the session count only joins the footer when
there is more than one session on it — a panel watching one session keeps
exactly the footer it always had.

Ids are boxed to four characters by field_display.last4, the same rule the log
uses, and each one is an OSC 8 hyperlink to the row for that agent in the page
session_page.py writes. Four characters cannot be pasted anywhere; the link is
what makes them worth printing.

## The name beside each id

`0ccf/logger session` and `3f2a/Explore`: the id, a bare `/`, and what the
thing is called. field_display.PAIR_SEPARATOR is that rule, shared with the log
for the same reason — the `/` means "the thing on the right says the thing on
the left again, in a form a person reads" — so one shape means one thing across
the panel and the log. See
notes/features/logger/adrs/sessionAgentNameColumns.md. The separator is brown
like every other separator here, and the name takes its id's colour, because
the two halves are one field.

Names are cut to field_display.NAME_LIMIT, the same limit the log line uses
and cut from the same end: the front of a session title or an agent name is
what tells it apart from the next one. The limit is a ceiling and not a column
— a name shorter than it costs the line nothing, since what follows is measured
from where the label actually ends.

An agent with no name prints its id and nothing else, with no marker where the
name would go. The panel collapses both of the log's absences itself — a NULL
that means nobody spoke, and UNKNOWN_AGENT_NAME, the marker that means somebody
should have — because the log keeps every row and can afford to tell them
apart, while the panel keeps one value per agent and neither absence gives it
anything to print. agent_claims.names_by_agent hands both over intact, on
purpose, so that a renderer that does want them apart still can. The commonest of them is not a gap at all: the main
thread of an ordinary session has no name, which is why the session line so
often carries a name and the agents under it do not.

## Where the skills go

On a line of their own, under the id and name they belong to, indented past the
connectors leading to it:

    ├─ c04d/general-purpose ?      12 files      31,455+ sonnet
    │    todo, notes

Not in a column of their own, for the reason a column would have to be as wide
as its widest cell on every line: one agent reaching for four skills would
indent every number on the frame, and the width is recomputed each poll, so it
would visibly jump on the frames where no agent has any skills at all. The
numbers are what the panel is watched for and they are what must not move.

Not trailing the id either, which is where they were until the names arrived.
Two ragged things after one id is one too many — a reader looking for the skill
list had to find where the name ended first, and a name is exactly as long as
somebody felt like making it. A line each keeps both readable and costs only
the agents that actually triggered something: an agent with no skills gets no
second line, which is the ordinary case.

The indent is two characters past the bars that lead to the agent, so the line
starts inside its agent rather than in the column a child's connector would
start in. The bars themselves continue exactly as they do on the line below, so
a skills line never breaks the tree it sits inside.

They are painted yellow, which is the colour log_format already gives every
`Skill Triggered` line, so one colour means one thing across the panel and the
log. Names are comma separated, in the order the agent first reached for each,
and a skill triggered four times is named once — the count is in the log, and
the panel is the glance.

Skills lines are not agents. The footer counts them nowhere, and neither does
the `… 3 more agents` line a frame too tall for its pane ends with — a panel
reporting three more agents when one of the three was a skill list would be
wrong about the only number on that line.

## What gives way when the pane is narrow

The trailing half of a label, on both kinds of line: the name after an agent's
id, and the skills under it. Never the id, and never a figure.

Both are cut on their own and their identity — the connectors, the boxed id,
any `?` — keeps its colour and its hyperlink. That is deliberately not what
_fit does to a whole label, which drops decoration wholesale because it cannot
know whether the cut fell inside an escape sequence; see _fit_label.

Four marks stand in for something a number cannot say, and all of them are the
project's existing vocabulary rather than new signs:

    ?      this agent's parent could not be resolved, so it is drawn under the
           session rather than where it belongs. Red, because red already means
           "a gap, not an answer" everywhere in this log. Which of the three
           causes it was is on the click-through page: the panel is the glance.
    +      at least this much — some of this agent's reads carried no estimate.
           A NULL is never summed as though it were a zero.
    null   nothing under this agent was measured at all.
           field_display.MISSING_VALUE, so the absence reads the same here, in
           the log line and in file_read_tail.
    sonnet?  the same red `?`, on the unit word rather than beside the id: this
           agent never said which model it ran, so the figure is the estimate
           as it was measured and the word beside it is the column it came
           from rather than a model. Its position says which gap it is — the id
           column marks a lineage, the unit column marks a model.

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

import model_family
import session_cost
import session_tree
import time_utils
from ansi import DARK_BROWN, DARK_GREEN, GRAY, GREEN, RED, YELLOW, paint
from field_display import MISSING_VALUE, NAME_LIMIT, PAIR_SEPARATOR, last4
from log_values import UNKNOWN_AGENT_NAME, UNKNOWN_EFFORT

# One piece of a line: what it measures as, and what is actually written. The
# two differ by however much colour and hyperlinking was wrapped around it, and
# every width decision is made on `plain`.
Cell = namedtuple("Cell", "plain painted")

# One line's label, in the two parts it is cut in. `identity` is what the line
# is anchored on and never loses — on an agent line the connectors, the boxed
# id and any `?`, and on a skills line the connectors alone — and is the part
# that carries the hyperlink. `trailing` is what follows it and is the part
# that gives way when the label does not fit: the agent's name on the one, the
# skill list on the other. Both are Cells.
#
# `color` is what `trailing` is painted in, kept beside it because a cut has to
# repaint what it kept — the cut text is plain, and the colour it should go
# back to is not something the cut can work out from the painted string it
# threw away.
Label = namedtuple("Label", "identity trailing color")

# A line carrying no figures: the skills one agent reached for, drawn under its
# id. A type of its own rather than a row whose numbers are blank, for the
# reason _SEPARATOR is a sentinel — a row goes through _line, which writes a
# unit word after every figure, so a row of empty cells would draw a bare
# `files sonnet` where the skills should end.
SkillLine = namedtuple("SkillLine", "label")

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
_AT_LEAST = "+"

# What separates the skills from each other.
_SKILL_SEPARATOR = ", "

# How far a skills line is indented past the bars leading to its agent. Two
# characters, which is enough to clear the column a child's connector starts in
# — the line a skills list would otherwise be mistaken for.
_SKILL_INDENT = "  "

# The fewest characters of a trailing label worth printing before the ellipsis.
# Below it the tail says nothing a reader can act on — `n…` could be `notes` or
# `notebook` — and the space is better spent on the id, so the trailing part is
# dropped from the line entirely rather than teased.
_MIN_TRAILING = 4

# Three number columns on every line: how many files, what reading them cost,
# and how full the context is. The unit word after the first is always `files`
# and after the third always `ctx`; after the second it is the model that agent
# ran, so that column says whose number it is without a header the panel has
# nowhere to put.
#
# `ctx` is last, so it is the first column dropped when the pane is too narrow
# for all three — the rule _widths already follows, from the right. It goes
# first rather than last despite being the figure a budget is read against,
# because it is also the one figure a reader can get elsewhere: it is on the
# `/context` command and in the status line, where a file count is nowhere but
# here.
_FILES = "files"
_CONTEXT = "ctx"
_COLUMN_COUNT = 3
_GUTTER = "    "

# What marks a token figure whose model was never recorded. The figure is the
# sonnet estimate — see model_family — and this says the word beside it names
# the column rather than a model. Red and `?`, which is what a gap already
# looks like everywhere else in this log.
_UNRECORDED_MARK = "?"

# Never narrower than this while the pane has room for it: below it the label
# column holds nothing but a connector, and the frame stops saying anything at
# all. A pane narrower than the floor gets the pane's own width — frame promises
# never to draw wider than it was asked, and that promise outranks this floor.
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
        return Cell(MISSING_VALUE, style.paint(MISSING_VALUE, GRAY))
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
    label_width, columns, units = _widths(
        [row for row in rows if _is_agent(row)], width)
    lines = [_drawn(row, label_width, columns, units, width, marks, style)
             for row in rows]
    footer = _footer([tree for tree, _ in trees], marks, width, style)
    return _fit_height(lines, rows, footer, height, marks, style)


def _drawn(row, label_width, columns, units, width, marks, style):
    """One row as the line it writes: a gap, a skills line, or an agent's.

    A skills line is cut to the whole frame's width rather than to the label
    column's. It has no figures to keep clear of, so the columns to its right
    are empty space, and a skill list that stopped at the label column would be
    cut where nothing was in its way.
    """
    if row is _SEPARATOR:
        return ""
    if isinstance(row, SkillLine):
        return _fit_label(row.label, width, marks, style).painted.rstrip()
    return _line(row, label_width, columns, units, marks, style)


def _is_agent(row):
    """Whether this row is one that carries figures, and so sets the widths."""
    return row is not _SEPARATOR and not isinstance(row, SkillLine)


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

    An agent row is (Label, [number Cells]) and is followed by a SkillLine when
    that agent reached for anything — so the number of rows is no longer the
    number of agents, which _widths and _fit_height both have to know. The
    tree's shape is baked into the labels here rather than carried alongside
    them, because a connector is text on the line like everything else once it
    has been decided.
    """
    rows = [(_session_label(tree, url_for, marks, style),
             _numbers(tree.main, tree.main_model, tree.main_effort,
                      tree.main_context, style))]
    _add_skills(rows, tree.main_skills, _SKILL_INDENT, marks, style)
    flattened = session_tree.flatten(tree)
    for index, (_, node) in enumerate(flattened):
        rows.append((_agent_label(node, _prefix(flattened, index, marks),
                                  url_for, marks, style),
                     _numbers(node.totals, node.model, node.effort,
                              node.context, style)))
        _add_skills(rows, node.skills, _skill_prefix(flattened, index, marks),
                    marks, style)
    return rows


def _add_skills(rows, names, prefix, marks, style):
    """The skills line under the row just added, when there is one to draw.

    Nothing at all when the agent reached for none, rather than a blank line:
    not triggering a skill is the ordinary case, and a frame that spent a line
    on every agent saying so would be half empty.
    """
    if not names:
        return
    rows.append(SkillLine(Label(
        identity=Cell(prefix, style.paint(prefix, DARK_BROWN)),
        trailing=_skills(names, style),
        color=YELLOW)))


def _skill_prefix(flattened, index, marks):
    """The bars leading to an agent's skills line, and its indent.

    One level deeper than _prefix goes: the agent's own level gets a bar too,
    drawn when the agent has siblings still to come and blank when it is the
    last of them. That is what a child of this agent would carry at that level,
    and it has to be, or the skills line would break the tree it sits inside.

    An agent's own children come after this line and are deeper, so they never
    make the agent's level continue on their account — they draw their own
    connectors one level in.
    """
    depth, _ = flattened[index]
    parts = [marks.blank if _is_last(flattened, index, level) else marks.through
             for level in range(depth + 1)]
    return "".join(parts) + _SKILL_INDENT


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


def _session_label(tree, url_for, marks, style):
    """The session line's label: `session 0ccf`, and what the session is called.

    The name is inside the hyperlink with the id, unlike an agent's: the whole
    of `session 0ccf/logger session` is one thing to click, and there is no
    second target on the line for a click to land on by mistake.
    """
    text = _SESSION_LABEL + last4(tree.session_id)
    named = _named(Cell(text, style.paint(text, GREEN)), tree.session_name,
                   GREEN, marks, style)
    identity = _linked(named, tree.session_id, url_for, session=True)
    return Label(identity=identity, trailing=Cell("", ""), color=GREEN)


def _agent_label(node, prefix, url_for, marks, style):
    boxed = last4(node.agent_id)
    text = prefix + boxed
    painted = style.paint(prefix, DARK_BROWN) + style.paint(boxed, DARK_GREEN)
    if node.unresolved:
        text += _UNRESOLVED_MARK
        painted += style.paint(_UNRESOLVED_MARK, RED)
    identity = _linked(Cell(text, painted), node.agent_id, url_for)
    return Label(identity=identity,
                 trailing=_name(node.name, DARK_GREEN, marks, style),
                 color=DARK_GREEN)


def _named(cell, name, color, marks, style):
    """A cell with the name that says it again appended, if it has one.

    Used where the name has to sit inside the identity rather than trail it —
    the session line, whose name is not what gives way when the pane is narrow
    because the line has nothing else on it to give.
    """
    trailing = _name(name, color, marks, style)
    return Cell(cell.plain + trailing.plain, cell.painted + trailing.painted)


def _name(name, color, marks, style):
    """What a thing is called, as the text trailing the id that says it too.

    An empty Cell when nothing named it — no marker where the name would go.
    Both of the log's absences are collapsed here, a NULL and
    UNKNOWN_AGENT_NAME alike: agent_claims.names_by_agent hands them over
    intact, and the module docstring says why the panel does not keep them
    apart the way the log does.

    Cut to NAME_LIMIT here rather than by the width fitting below, because the
    limit is about what a name is worth reading and the fitting is about what
    the pane can hold — a wide pane still has no use for the tail of a
    forty-character agent name.
    """
    if not name or name == UNKNOWN_AGENT_NAME:
        return Cell("", "")
    cut = _fit(Cell(name, name), NAME_LIMIT, marks).plain
    text = PAIR_SEPARATOR + cut
    return Cell(text, style.paint(PAIR_SEPARATOR, DARK_BROWN)
                + style.paint(cut, color))


def _skills(names, style):
    """The skills an agent reached for, as the text of the line under its id.

    Comma separated, in the order it first reached for each. The caller draws
    no line at all when there are none, so this is never asked for an empty
    list — not triggering a skill is the ordinary case and it costs no line.
    """
    text = _SKILL_SEPARATOR.join(names)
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


def _numbers(totals, model, effort, context, style):
    """The three figures for one agent, with a `null` for each it has none of.

    One token figure rather than two: the reads are the same reads either way,
    and costing them under both models puts a number on the line that no agent
    ever paid. `model` picks which of the two estimates is this one's, and is
    also the unit word printed beside the figure — see
    notes/features/telemetry/adrs/costedByModelRan.md.

    A synthesised agent — one named as a parent that read nothing itself — has
    no totals at all, which is not the same as totals that came to zero, and
    prints as the same `null` a missing estimate does.

    The context is asked for separately rather than taken off `totals`, because
    the two absences are independent: an agent that triggered a skill and read
    nothing has a measured context and no totals, and an agent Claude Code
    started internally has read plenty and can never be measured. Neither
    absence may blank the other's figure.

    It is passed through `number` with no unmeasured count, so it prints as a
    figure or as `null` and never carries a `+`. The `+` means "some of the
    reads behind this sum were not estimated", and a context is one reading
    rather than a sum — there is no part of it that could be missing.
    """
    cost = session_cost.of_agent(totals, model)
    units = [_unit(_FILES, style), _token_unit(model, effort, cost, style),
             _unit(_CONTEXT, style)]
    measured = Figure(number(context, 0, style), units[2])
    if cost is None:
        blank = Cell(MISSING_VALUE, style.paint(MISSING_VALUE, GRAY))
        return [Figure(blank, units[0]), Figure(blank, units[1]), measured]
    files = "{:,}".format(totals.files)
    tokens = number(cost.tokens, cost.unmeasured, style)
    return [Figure(Cell(files, files), units[0]), Figure(tokens, units[1]),
            measured]


def _unit(word, style):
    """A unit word, grey like every other label on the frame."""
    return Cell(word, style.paint(word, GRAY))


def _token_unit(model, effort, cost, style):
    """The word after the token figure: which model's estimate this is, and at
    what effort it ran.

    An agent that never said what it ran gets the sonnet word and a red `?`.
    The figure under it is real — it is what the estimate measured, before
    opus's constant — so the honest thing is to print it and say the word is
    the column rather than a model, rather than to blank a number that was
    measured or to pick one of the two silently. Whether it is a fallback is
    session_cost's answer; the mark is this module's, because the page writes
    the same fact as a sentence.

    An agent with no totals has no cost to ask, so the word is read off its
    model directly — it still has to be there for the blank under it.
    """
    unrecorded = model_family.of(model) == model_family.UNKNOWN if cost is None \
        else cost.unrecorded
    if unrecorded:
        word = Cell(model_family.SONNET + _UNRECORDED_MARK,
                    style.paint(model_family.SONNET, GRAY)
                    + style.paint(_UNRECORDED_MARK, RED))
    else:
        word = _unit(model_family.name(model) if cost is None else cost.family,
                     style)
    return _with_effort(word, effort, style)


def _with_effort(word, effort, style):
    """The unit word with the effort this agent ran at written after it.

    `sonnet/low`, the pair field_display.PAIR_SEPARATOR is for and the one the
    log line already prints — a model and the effort it ran at read as one
    field. `haiku/none` is not a gap: NO_EFFORT is a model that takes no effort
    parameter, which is worth as much on a live panel as a level is.

    Nothing at all when nothing observed it, the way _name prints no marker
    where a name would go. The panel's gaps are the figures — a `null` there
    stands for a measurement that has not happened — and a fourth of them in
    the unit column would spend width on saying that a word this frame does not
    need is missing. The page is where every absence is spelled out.
    """
    spoken = _spoken_effort(effort)
    if spoken is None:
        return word
    text = PAIR_SEPARATOR + spoken
    return Cell(word.plain + text, word.painted + style.paint(text, GRAY))


def _spoken_effort(effort):
    """The effort worth a word beside the model, or None for the two absences.

    The NULL is a row written before the column existed and the marker is an
    agent nothing had observed yet — see notes/unknownLogValues.md for the
    distinction. Neither is an effort, and the panel treats them alike; only
    the page, which has room to say which, keeps them apart.
    """
    if not effort or effort == UNKNOWN_EFFORT:
        return None
    return effort


def _widths(rows, width):
    """(label column width, [figure widths], [unit widths]), inside `width`.

    The number columns are as wide as their widest figure: a figure that
    wrapped or was cut would be a wrong number rather than a shortened one. The
    label column takes whatever is left, and is what gets cut first when the
    pane is narrow — a connector and an id lose their tail and stay readable.

    Below the width where even that leaves nothing, whole columns go instead,
    from the right: the context goes first, then the token figure, and the file
    count is the last thing worth keeping. The order is the columns' own — see
    _COLUMN_COUNT for why the context sits where it drops first. Dropping a column is honest in a way squeezing
    one is not — a missing column is visibly missing, where a number cut to
    four digits looks like a number.

    Measured over every row of the frame, which on a multi-session frame is
    every session's rows. A width recomputed per session would step in and out
    down the frame, and two figures that cannot be compared by eye are worth
    less than the few columns the widest one costs.

    The unit words are measured the same way, and handed back rather than only
    counted. They vary by line now that each names the model its agent ran and
    the effort it ran at, so taking the widest is what keeps a frame holding
    both `opus/xhigh` and `haiku/none` inside the width it was given — and _line
    needs the same figure to pad against, or the column after a short unit
    starts further left than the column after a long one.

    Only the rows that carry figures are measured. A skills line has none, and
    it is drawn against the whole frame's width rather than against the label
    column, so a long skill list can neither widen a column nor be cut by one.

    No rows at all — a frame with no sessions on it — is zero-wide columns
    rather than an error, so an empty frame is still a footer and not a
    traceback.

    The label floor is capped by the pane. Once every number column has been
    dropped there is nothing left to trade, and a floor of 12 against a pane of
    10 emitted 12-column lines out of a frame whose docstring promises never to
    be wider than asked.
    """
    columns = [_widest(rows, index, lambda figure: figure.cell)
               for index in range(_COLUMN_COUNT)]
    units = [_widest(rows, index, lambda figure: figure.unit)
             for index in range(_COLUMN_COUNT)]
    while columns and _fixed_width(columns, units) + _MIN_LABEL_WIDTH > width:
        columns.pop()
        units.pop()
    room = width - _fixed_width(columns, units)
    return (min(width, max(_MIN_LABEL_WIDTH, room)), columns, units)


def _widest(rows, index, part):
    """The widest one column's figures or units measure across the frame."""
    return max((len(part(row[1][index]).plain) for row in rows), default=0)


def _fixed_width(columns, units):
    """What the number columns and their units take, gutters included."""
    return sum(size + unit + 1 + len(_GUTTER)
               for size, unit in zip(columns, units))


def _line(row, label_width, columns, units, marks, style):
    """One agent's line: the label, then the figures with their units.

    The units repeat on every line rather than sitting in a header, because a
    panel has no header row that stays put while it is redrawn, and a column of
    bare numbers whose meaning is off the top of the pane is worse than the
    seven characters it saves. Repeating them is also what lets the token unit
    differ from line to line, which is how a mixed frame says which agent ran
    which model and at what effort without a column of its own.

    A unit is padded out to its column's widest, because a unit that varies by
    line is not the last thing on the line — the context figure follows the
    token word, and an unpadded `opus/xhigh` pushed that figure nine characters
    right of where `sonnet` left it, so a column meant to be read down the frame
    stepped in and out on every row. The width is already reserved either way:
    _fixed_width counts the widest unit, so padding spends space the line was
    given rather than taking any. The trailing run is stripped, so the last unit
    on a line still costs nothing.
    """
    label, numbers = row
    fitted = _fit_label(label, label_width, marks, style)
    parts = [fitted.painted, " " * (label_width - len(fitted.plain))]
    for size, unit, figure in zip(columns, units, numbers):
        parts.append(_GUTTER)
        parts.append(" " * (size - len(figure.cell.plain)))
        parts.append(figure.cell.painted)
        parts.append(" " + figure.unit.painted)
        parts.append(" " * (unit - len(figure.unit.plain)))
    return "".join(parts).rstrip()


def _fit_label(label, width, marks, style):
    """The identity and its trailing half as one cell, cut from the tail end.

    _fit cuts a cell by dropping its decoration, because it cannot know whether
    the cut fell inside an escape sequence. That is the right answer for one
    opaque string and the wrong one here: it would take the hyperlink off the
    id — the thing the truncated id exists to carry — the moment an agent's
    name ran one character too long for the pane.

    So the two parts are cut separately. The identity is never cut while the
    trailing half has anything left to give: that half is truncated on its own,
    and its cut text is repainted in the colour the label carries for it rather
    than handed to _fit's plain fallback, because neither a name nor a list of
    skill names holds an escape sequence to cut in half. Only when even the
    bare identity does not fit does this fall back to _fit, which is the case
    that colour is worth losing for.
    """
    whole = Cell(label.identity.plain + label.trailing.plain,
                 label.identity.painted + label.trailing.painted)
    if len(whole.plain) <= width:
        return whole
    room = width - len(label.identity.plain)
    floor = _MIN_TRAILING + len(marks.ellipsis)
    if not label.trailing.plain or room < floor:
        return _fit(label.identity, width, marks)
    cut = _fit(Cell(label.trailing.plain, label.trailing.plain),
               room, marks).plain
    return Cell(label.identity.plain + cut,
                label.identity.painted + style.paint(cut, label.color))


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
    totals = session_cost.combined(tree.totals for tree in trees)
    fields = []
    if len(trees) != 1:
        fields.append("{:,} session{}".format(len(trees), _plural(len(trees))))
    fields.extend([
        "{:,} agent{}".format(totals.agents, _plural(totals.agents)),
        "{:,} files".format(totals.files),
    ])
    fields.extend(_token_fields(totals))
    if totals.last_read_at is not None:
        fields.append(time_utils.format_time_short(totals.last_read_at))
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
    return ["{} {}{}".format(number(cost.tokens, cost.unmeasured).plain,
                             cost.family,
                             _UNRECORDED_MARK if cost.unrecorded else "")
            for cost in session_cost.of_session(totals)]


def _fit_height(lines, rows, footer, height, marks, style):
    """The frame cut to `height`, keeping the footer and saying what was lost.

    The footer is kept whatever else goes: it is the total the panel is watched
    for, and it is one line. The agents that did not fit are counted rather
    than silently dropped — a panel that quietly shows five of fifty agents
    reads exactly like a session that spawned five.

    Only agents are counted. The blank lines between stacked sessions are
    spacing rather than content, and a skills line is one agent's second line
    rather than another agent — a frame reporting "3 more agents" when one of
    the three was a gap and another a skill list would be wrong about the only
    number on that line. Which is why `rows` comes in beside `lines`: by this
    point a line is text, and what kind of thing it was is only on the row it
    was drawn from.

    A cut landing just after one of those blanks drops it as well, so the count
    never trails a gap that separates it from nothing.
    """
    blank_and_footer = 2
    room = height - blank_and_footer
    if room < 1:
        return [footer][:max(height, 0)]
    if len(lines) <= room:
        return lines + ["", footer]
    dropped = sum(1 for row in rows[room - 1:] if _is_agent(row))
    more = _MORE.format(dropped, _plural(dropped))
    return (_without_trailing_blank(lines[:room - 1])
            + [style.paint(marks.ellipsis + " " + more, GRAY), "", footer])


def _without_trailing_blank(lines):
    """The kept lines, with a separator left dangling by the cut removed."""
    return lines[:-1] if lines and not lines[-1] else lines


def _plural(count):
    return "" if count == 1 else "s"
