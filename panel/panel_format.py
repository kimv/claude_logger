"""One frame of the panel: each session's agent tree, stacked, under one
footer, never wider or taller than the pane.

Everything is measured on plain text and painted afterwards. What a frame
looks like is notes/features/telemetry/telemetry.md; the figure and unit rules
are in notes/features/telemetry/adrs/costedByModelRan.md, effortBesideModel.md
and contextMeasuredReadsEstimated.md; stacking in oneTreePerSession.md.
"""

from collections import namedtuple

from panel import (clock, cost, model_family, model_word, page,
                   top_agents)
from panel.ansi import (CYAN, DARK_BROWN, DARK_GREEN, GRAY, GREEN, PAINTED,
                        PLAIN, RED, Style, YELLOW)
from panel.short_number import short
from panel.tree import flatten
from panel.values import UNKNOWN_AGENT_NAME, UNKNOWN_EFFORT

Cell = namedtuple("Cell", "plain painted")
Label = namedtuple("Label", "identity trailing color badge link",
                   defaults=(Cell("", ""), None))
Link = namedtuple("Link", "style target anchor")
ProjectLine = namedtuple("ProjectLine", "text")
WorktreeLine = namedtuple("WorktreeLine", "label")
SkillLine = namedtuple("SkillLine", "label")
MoreLine = namedtuple("MoreLine", "count")
Figure = namedtuple("Figure", "cell unit")
Column = namedtuple("Column", "index size unit")
Frame = namedtuple("Frame", "lines targets pages", defaults=(None,))
Target = namedtuple("Target", "line start end session_id")

PAIR_SEPARATOR = "/"
MISSING_VALUE = "null"
NAME_LIMIT = 30

_BRANCH, _LAST, _THROUGH, _BLANK = "├─ ", "└─ ", "│  ", "   "
_ASCII_BRANCH, _ASCII_LAST, _ASCII_THROUGH = "+- ", "\\- ", "|  "
_ELLIPSIS = "…"
_ASCII_ELLIPSIS = "..."
_MIDDOT = " · "
_ASCII_MIDDOT = " | "
_RESETS = "↻"
_ASCII_RESETS = "@"
_TIMES = "×"
_ASCII_TIMES = "x"
_WORKTREE = "⌂"
_ASCII_WORKTREE = "^"

_UNRESOLVED_MARK = " ?"
_COMPACTED = "compacted"
_AT_LEAST = "+"
_EFFORT_LETTERS = 3
_SKILL_SEPARATOR = ", "
_SKILL_INDENT = "  "
_MIN_TRAILING = 4

_FILES = "files"
_CONTEXT = "ctx"
_TOKEN_COLUMN = 1
_CONTEXT_COLUMN = 2
_COLUMN_SETS = ((0, 1, 2), (2,), ())
_GUTTER = "    "
_FILES_JOIN = "->"
_MIN_LABEL_WIDTH = 12

_MORE = "{} more agent{}"
_BLANK_AND_FOOTER = 2
_SEPARATOR = None


def last4(id_str):
    """The last four characters of an id: the tail, since one generator's ids
    share their front."""
    return id_str[-4:]


def number(value, unmeasured, style=PAINTED):
    """A token total as it prints: the figure, grey `null` for a NULL that is
    never a zero, or the figure and a grey `+` when some read went unmeasured."""
    if value is None:
        return Cell(MISSING_VALUE, style.paint(MISSING_VALUE, GRAY))
    figure = short(value)
    if not unmeasured:
        return Cell(figure, figure)
    return Cell(figure + _AT_LEAST, figure + style.paint(_AT_LEAST, GRAY))


def frames(trees, width, height, unicode_safe=True, decorated=True,
           pages=None, cap=top_agents.CAP):
    """Several panel.tree.Trees as the lines of one frame: a tree each, a
    blank between neighbours, one footer summing all, columns measured across
    the whole frame; `unicode_safe` False draws ASCII marks, `decorated`
    False no colour, `pages` maps a session id to the page its ids open, and
    `cap` is how many agents a tree draws, None for every one."""
    return laid_out(trees, width, height, unicode_safe, decorated, pages,
                    cap).lines


def laid_out(trees, width, height, unicode_safe=True, decorated=True,
             pages=None, cap=top_agents.CAP):
    """The Frame `frames` draws, with a Target for each session line left on
    it naming the cells its `ctx` figure fills, where a click opens that
    session's subagent stats, and the `pages` its ids link into;
    notes/features/telemetry/adrs/contextClickOpensStats.md."""
    trees = list(trees)
    marks = Marks(unicode_safe)
    style = Style(decorated=decorated)
    rows = _stacked(trees, marks, style, pages, cap)
    label_width, columns = _widths(
        [row for row in rows if _is_agent(row)], width)
    lines = [_drawn(row, label_width, columns, width, marks, style)
             for row in rows]
    footer = _footer(trees, marks, width, style)
    kept = _kept_count(lines, rows, height)
    return Frame(_fit_height(lines, rows, footer, (width, height), marks,
                             style),
                 _context_targets(rows[:kept], label_width, columns), pages)


class Marks:
    """The characters a frame is drawn from, in whichever set will encode."""

    def __init__(self, unicode_safe):
        self.branch = _BRANCH if unicode_safe else _ASCII_BRANCH
        self.last = _LAST if unicode_safe else _ASCII_LAST
        self.through = _THROUGH if unicode_safe else _ASCII_THROUGH
        self.blank = _BLANK
        self.ellipsis = _ELLIPSIS if unicode_safe else _ASCII_ELLIPSIS
        self.separator = _MIDDOT if unicode_safe else _ASCII_MIDDOT
        self.resets = _RESETS if unicode_safe else _ASCII_RESETS
        self.times = _TIMES if unicode_safe else _ASCII_TIMES
        self.worktree = _WORKTREE if unicode_safe else _ASCII_WORKTREE


def _stacked(trees, marks, style, pages=None, cap=top_agents.CAP):
    """Every tree's rows in order, a separator between neighbours and never
    after the last; each tree's ids link into its own session's page."""
    stacked = []
    for tree in trees:
        if stacked:
            stacked.append(_SEPARATOR)
        stacked.extend(_rows(tree, marks,
                             style.for_page((pages or {}).get(
                                 tree.session_id)), cap))
    return stacked


def _rows(tree, marks, style, cap):
    """The session's project and its row, then each agent's in drawing order, a
    WorktreeLine after any in a worktree of its own and a SkillLine after any
    that reached for one; the tree's shape becomes connector text here."""
    rows = _project_rows(tree) + [_session_row(tree, marks, style)]
    _add_skills(rows, tree.main_skills, _SKILL_INDENT, style)
    flattened, dropped = top_agents.drawn(flatten(tree), cap)
    for index, (_, node) in enumerate(flattened):
        rows.append((agent_label(node, _prefix(flattened, index, marks),
                                 marks, style),
                     _numbers(node.totals, node.model, node.effort,
                              node.context, style)))
        under = _skill_prefix(flattened, index, marks)
        _add_worktree(rows, node.worktree, under, marks, style)
        _add_skills(rows, node.skills, under, style)
    if dropped:
        rows.append(MoreLine(dropped))
    return rows


def _project_rows(tree):
    """The line above the session's naming where it runs, none for a session
    no row placed; notes/features/telemetry/adrs/projectAboveSession.md."""
    return [ProjectLine(tree.project)] if tree.project else []


def _session_row(tree, marks, style):
    """The session's own row, its figures the main thread's."""
    return (_session_label(tree, marks, style),
            _numbers(tree.main, tree.main_model, tree.main_effort,
                     tree.main_context, style))


def _add_worktree(rows, name, prefix, marks, style):
    """A grey `⌂ <worktree>` line under the row just added, no line for an
    agent in the session's own; apart from the name, so NAME_LIMIT leaves it
    whole."""
    if not name:
        return
    text = marks.worktree + " " + name
    rows.append(WorktreeLine(Label(
        identity=Cell(prefix, style.paint(prefix, DARK_BROWN)),
        trailing=Cell(text, style.paint(text, GRAY)),
        color=GRAY)))


def _add_skills(rows, names, prefix, style):
    """A yellow skills line under the row just added; no line at all when the
    agent reached for none."""
    if not names:
        return
    rows.append(SkillLine(Label(
        identity=Cell(prefix, style.paint(prefix, DARK_BROWN)),
        trailing=_skills(names, style),
        color=YELLOW)))


def _skill_prefix(flattened, index, marks):
    """The bars leading to an agent's worktree and skills lines, one level past
    _prefix and then the indent, so each sits inside its agent and breaks no
    tree."""
    depth, _ = flattened[index]
    parts = [marks.blank if _is_last(flattened, index, level)
             else marks.through for level in range(depth + 1)]
    return "".join(parts) + _SKILL_INDENT


def _prefix(flattened, index, marks):
    """The connectors leading to this line, read off the drawing order."""
    depth, _ = flattened[index]
    parts = [marks.blank if _is_last(flattened, index, level)
             else marks.through for level in range(depth)]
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


def _session_label(tree, marks, style):
    """The id's tail, `0ccf`, as the identity with the session's name trailing
    it, both one link into the page, so a narrow pane cuts the name and never
    the id or its colour, and how many times it compacted after both."""
    text = last4(tree.session_id)
    link = Link(style, tree.session_id, page.MAIN_ANCHOR)
    name = _name(tree.session_name, GREEN, marks, style)
    return Label(identity=Cell(text, _linked(style.paint(text, GREEN), link)),
                 trailing=Cell(name.plain, _linked(name.painted, link)),
                 color=GREEN,
                 badge=_compactions(tree.compactions, marks, style),
                 link=link)


def _linked(painted, link):
    """`painted` made clickable to `link`, and left as it is with no link or
    nothing to click; the link keeps the style of the page it opens, since a
    cut is drawn later in the frame's own, and the full id it carries lets an
    id and a name wrapped apart highlight as one run."""
    if link is None or not painted:
        return painted
    return link.style.linked(painted, link.target, link.anchor)


def _compactions(count, marks, style):
    """` compacted 2×`, the word grey like every unit, or an empty Cell for a
    session or subagent that never compacted;
    notes/features/telemetry/adrs/cutAtTheCompaction.md."""
    if not count:
        return Cell("", "")
    figure = short(count) + marks.times
    return Cell(" " + _COMPACTED + " " + figure,
                " " + style.paint(_COMPACTED, GRAY) + " " + figure)


def agent_label(node, prefix, marks, style):
    """A subagent's connectors and id tail, its name trailing them and how
    many times it compacted after both, as the session's label is drawn."""
    boxed = last4(node.agent_id)
    text = prefix + boxed
    painted = style.paint(prefix, DARK_BROWN) + style.linked(
        style.paint(boxed, DARK_GREEN), node.agent_id,
        page.anchor(node.agent_id))
    if node.unresolved:
        text += _UNRESOLVED_MARK
        painted += style.paint(_UNRESOLVED_MARK, RED)
    return Label(identity=Cell(text, painted),
                 trailing=_name(node.name, DARK_GREEN, marks, style),
                 color=DARK_GREEN,
                 badge=_compactions(node.compactions, marks, style))


def _name(name, color, marks, style):
    """`/name` trailing an id, cut to NAME_LIMIT; an empty Cell for a NULL and
    for UNKNOWN_AGENT_NAME alike, with no marker where the name would go."""
    if not name or name == UNKNOWN_AGENT_NAME:
        return Cell("", "")
    cut = fit(Cell(name, name), NAME_LIMIT, marks).plain
    text = PAIR_SEPARATOR + cut
    return Cell(text, style.paint(PAIR_SEPARATOR, DARK_BROWN)
                + style.paint(cut, color))


def _skills(names, style):
    """The skills an agent reached for, comma separated in first-use order."""
    text = _SKILL_SEPARATOR.join(names)
    return Cell(text, style.paint(text, YELLOW))


def _numbers(totals, model, effort, context, style):
    """The three Figures for one agent, `null` for each it has none of; the
    context is asked for apart from the totals, since the two absences are
    independent, and never carries a `+`."""
    figure = cost.of_agent(totals, model)
    units = [_unit(_FILES, style), _token_unit(model, effort, figure, style),
             _unit(_CONTEXT, style)]
    measured = Figure(number(context, 0, style), units[2])
    if figure is None:
        blank = Cell(MISSING_VALUE, style.paint(MISSING_VALUE, GRAY))
        return [Figure(blank, units[0]), Figure(blank, units[1]), measured]
    files = short(totals.files)
    tokens = number(figure.tokens, figure.unmeasured, style)
    return [Figure(Cell(files, files), units[0]), Figure(tokens, units[1]),
            measured]


def _unit(word, style):
    """A unit word, grey like every other label on the frame."""
    return Cell(word, style.paint(word, GRAY))


def _token_unit(model, effort, figure, style):
    """The word after the token figure: two letters in the family's own
    colour, or a red `??` when the agent never said what it ran, then the
    effort after it."""
    text, color = model_word.of(_family_word(model, figure))
    return _with_effort(Cell(text, style.paint(text, color)), effort, style)


def _family_word(model, figure):
    """Which family the unit word names: the figure's own, the model's where
    there are no totals, and UNKNOWN wherever the agent never said."""
    if figure is None:
        return model_family.name(model)
    return model_family.UNKNOWN if figure.unrecorded else figure.family


def _with_effort(word, effort, style):
    """The unit word with grey `/eff` after it, cut to three letters: `none`
    prints, a NULL and UNKNOWN_EFFORT print nothing;
    notes/features/telemetry/adrs/effortBesideModel.md."""
    spoken = _spoken_effort(effort)
    if spoken is None:
        return word
    text = PAIR_SEPARATOR + spoken
    return Cell(word.plain + text, word.painted + style.paint(text, GRAY))


def _spoken_effort(effort):
    if not effort or effort == UNKNOWN_EFFORT:
        return None
    return effort[:_EFFORT_LETTERS]


def _widths(rows, width):
    """(label width, [Column]) inside `width`: the first of _COLUMN_SETS that
    fits beside the label floor, so a narrow pane keeps `ctx` and drops the
    files and tokens; notes/features/telemetry/adrs/contextOutlastsReads.md."""
    for kept in _COLUMN_SETS:
        columns = [_measured(rows, index) for index in kept]
        if _fixed_width(columns) + _MIN_LABEL_WIDTH <= width:
            break
    room = width - _fixed_width(columns)
    return (min(width, max(_MIN_LABEL_WIDTH, room)), columns)


def _measured(rows, index):
    """One Column as wide as its widest figure and unit over every agent row
    of the frame."""
    return Column(index, _widest(rows, index, lambda figure: figure.cell),
                  _widest(rows, index, lambda figure: figure.unit))


def _widest(rows, index, part):
    return max((len(part(row[1][index]).plain) for row in rows), default=0)


def _fixed_width(columns):
    """What the number columns and their units take, joins included."""
    return sum(_column_width(column) for column in columns)


def _join(index):
    """What stands left of a column: the gutter, or the `->` tying the token
    figure to the files it cost."""
    return _FILES_JOIN if index == _TOKEN_COLUMN else _GUTTER


def _drawn(row, label_width, columns, width, marks, style):
    """One row as its line: a gap, a project, worktree or skills line cut to
    the whole frame's width since nothing sits right of it, or an agent's."""
    if row is _SEPARATOR:
        return ""
    if isinstance(row, ProjectLine):
        return _project_line(row.text, width, marks, style)
    if isinstance(row, (WorktreeLine, SkillLine)):
        return fit_label(row.label, width, marks, style).painted.rstrip()
    if isinstance(row, MoreLine):
        return _more_line(row.count, width, marks, style)
    return _line(row, label_width, columns, marks, style)


def _is_agent(row):
    """Whether this row carries figures, and so sets widths and is counted."""
    return row is not _SEPARATOR and not isinstance(
        row, (ProjectLine, WorktreeLine, SkillLine, MoreLine))


def _project_line(text, width, marks, style):
    """The project in a cyan no other line wears, so it parts from the green
    session under it, cut to the pane and to nothing narrower."""
    return style.paint(fit(Cell(text, text), width, marks).plain, CYAN)


def _more_line(count, width, marks, style):
    """The grey line standing in for agents no line was drawn for, whether the
    tree left them out or the pane did, cut to the pane like every other."""
    text = marks.ellipsis + " " + _MORE.format(count, _plural(count))
    return style.paint(fit(Cell(text, text), width, marks).plain, GRAY)


def _line(row, label_width, columns, marks, style):
    """An agent's line: the fitted label, then each figure right-aligned with
    its unit padded to the column's widest, the trailing run stripped."""
    label, numbers = row
    fitted = fit_label(label, label_width, marks, style)
    parts = [fitted.painted, " " * (label_width - len(fitted.plain))]
    for column in columns:
        parts.extend(_column(column, numbers[column.index]))
    return "".join(parts).rstrip()


def _column(column, figure):
    """One figure and its unit: right aligned after a gutter, or hung off the
    `->` that ties the token column to the files it cost, whose slack falls
    after the unit instead so the column right of it still lines up."""
    slack = " " * (column.size - len(figure.cell.plain))
    body = [figure.cell.painted, " ", figure.unit.painted,
            " " * (column.unit - len(figure.unit.plain))]
    if column.index == _TOKEN_COLUMN:
        return [_FILES_JOIN] + body + [slack]
    return [_GUTTER, slack] + body


def fit_label(label, width, marks, style):
    """The label cut to `width`, its badge kept whole at the end whenever it
    fits beside the identity and dropped whole when not, since a cut count
    would read as a different one."""
    badge = label.badge
    if not badge.plain or len(label.identity.plain + badge.plain) > width:
        return _fit_named(label, width, marks, style)
    named = _fit_named(label, width - len(badge.plain), marks, style)
    return Cell(named.plain + badge.plain, named.painted + badge.painted)


def _fit_named(label, width, marks, style):
    """The identity and its trailing half as one cell: the trailing half is
    cut first and repainted in the label's colour and link; the identity is cut
    only when it does not fit alone, the one cut that costs the colour."""
    whole = Cell(label.identity.plain + label.trailing.plain,
                 label.identity.painted + label.trailing.painted)
    if len(whole.plain) <= width:
        return whole
    room = width - len(label.identity.plain)
    floor = _MIN_TRAILING + len(marks.ellipsis)
    if not label.trailing.plain or room < floor:
        return fit(label.identity, width, marks)
    cut = fit(Cell(label.trailing.plain, label.trailing.plain),
               room, marks).plain
    return Cell(label.identity.plain + cut,
                label.identity.painted
                + _linked(style.paint(cut, label.color), label.link))


def fit(cell, width, marks):
    """A cell cut to `width` on its plain text; a cut cell comes back
    undecorated, since a cut escape sequence corrupts the pane."""
    if len(cell.plain) <= width:
        return cell
    if width <= len(marks.ellipsis):
        return Cell(cell.plain[:width], cell.plain[:width])
    cut = cell.plain[:width - len(marks.ellipsis)] + marks.ellipsis
    return Cell(cut, cut)


def _footer(trees, marks, width, style):
    """One grey line: the session count only when the frame holds other than
    one, agents, files, a figure per family, the latest read's clock; no
    context total ever."""
    totals = cost.combined(tree.totals for tree in trees)
    fields = []
    if len(trees) != 1:
        fields.append("{} session{}".format(short(len(trees)),
                                            _plural(len(trees))))
    fields.extend([
        "{} agent{}".format(short(totals.agents), _plural(totals.agents)),
        "{} files".format(short(totals.files)),
    ])
    fields.extend(_token_fields(totals))
    if totals.last_read_at is not None:
        fields.append(clock.footer_clock(totals.last_read_at))
    text = marks.separator.join(fields)
    return style.paint(fit(Cell(text, text), width, marks).plain, GRAY)


def _token_fields(totals):
    """`<figure>[+] <word>` per family the frame's agents used, each with its
    own unmeasured count; nothing for a frame with no agents.

    The footer stays one grey line, so the word here carries no colour of its
    own where an agent's line does.
    """
    return ["{} {}".format(number(figure.tokens, figure.unmeasured,
                                  PLAIN).plain,
                           model_word.of(model_family.UNKNOWN
                                         if figure.unrecorded
                                         else figure.family)[0])
            for figure in cost.of_session(totals)]


def _fit_height(lines, rows, footer, size, marks, style):
    """The frame cut to the height of `size` keeping the footer and one
    `… N more agents` at the foot, counting every agent no line was left for."""
    width, height = size
    if height - _BLANK_AND_FOOTER < 1:
        return [footer][:max(height, 0)]
    kept = _kept_count(lines, rows, height)
    if kept == len(lines):
        return lines + ["", footer]
    dropped = sum(_dropped_by(row) for row in rows[kept:])
    return lines[:kept] + [_more_line(dropped, width, marks, style), "",
                           footer]


def _kept_count(lines, rows, height):
    """How many of the rows' lines a pane of `height` keeps over the blank
    and the footer: all of them when they fit, none when only the footer
    does, otherwise what _kept leaves beside the cut's own line."""
    room = height - _BLANK_AND_FOOTER
    if room < 1:
        return 0
    if len(lines) <= room:
        return len(lines)
    return _kept(rows, room - 1)


def _kept(rows, room):
    """How many rows survive the cut: no separator, project line or count of
    agents left dangling at the foot, the first two heading nothing there and
    the cut's own line absorbing the third."""
    while room and (rows[room - 1] is _SEPARATOR
                    or isinstance(rows[room - 1], (ProjectLine, MoreLine))):
        room -= 1
    return room


def _dropped_by(row):
    """How many agents a cut row stands for: itself, or all of those a tree
    had already left out."""
    if isinstance(row, MoreLine):
        return row.count
    return 1 if _is_agent(row) else 0


def _context_targets(rows, label_width, columns):
    """A Target per session line among `rows`, spanning its `ctx` figure and
    unit; none at all when the pane is too narrow to print the column."""
    context = next((column for column in columns
                    if column.index == _CONTEXT_COLUMN), None)
    if context is None:
        return []
    start = label_width + len(_GUTTER) + sum(
        _column_width(column) for column in columns[:columns.index(context)])
    end = start + context.size + 1 + context.unit
    return [Target(line, start, end, _session_of(row))
            for line, row in enumerate(rows)
            if _is_agent(row) and _session_of(row) is not None]


def _session_of(row):
    """The session an agent row is the own line of, None for a subagent's:
    only the session's label carries a Link of its own, since its id and name
    are wrapped apart and must open as one."""
    link = row[0].link
    return None if link is None else link.target


def _column_width(column):
    """What one number column takes on a line, its join included."""
    return column.size + column.unit + 1 + len(_join(column.index))


def _plural(count):
    return "" if count == 1 else "s"
