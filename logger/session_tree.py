"""One session's file reads, arranged as the tree of agents that made them.

The `file_reads` table is flat: one row per read, each naming the agent that
made it and that agent's parent. This turns a session's worth of those rows —
already folded to one row per agent by file_read_store.totals_by_agent — into
the tree session_panel.py draws, and nothing else. There is no I/O here and no
formatting: rows in, a Tree out, so the rules below can be read in one place
rather than picked out of a redraw loop.

The root of the tree is the *session*, and the session's own numbers are the
main thread's. That is not an approximation. Every agent in a session descends
from the main thread, so a root line for the session and a separate line for
the main thread would be the same node drawn twice, and the tree would be one
level deeper than the thing it describes for no gain. So `session 0ccf` reads
as "the main thread of session 0ccf", its direct subagents indent once, and
theirs indent twice.

The main thread is found by `agent_id == MAIN_AGENT_ID` and by nothing else —
never by also requiring a NULL parent. That marker exists for exactly this job
(see [[Marking the main agent]]), and rows written before `file_reads` had a
parent column at all hold NULL there, so the extra test would fail on precisely
the old data it looks like it is guarding.

Four cases put an agent somewhere other than under its named parent, and each
of them is a fact about the session rather than an error:

  * **A parent that is one of log_store.UNRESOLVED_PARENT_MARKERS.** The agent
    has a parent; the lineage map could not name it. It attaches directly under
    the session, which is log_format._depth's rule and its reasoning: per
    notes/Unknown log values.md the dominant cause is a subagent Claude Code
    started internally, which no registerable hook ever saw spawn — the
    expected, permanent case for an ordinary child rather than evidence of
    extra depth.
  * **A NULL parent on an agent that is not the main thread.** A row written
    before the column existed. Nothing is known about its lineage, which is the
    same state as the case above, so it is treated the same way.
  * **A parent naming an agent with no rows of its own.** A subagent that
    spawned a subagent and read nothing itself. It gets a synthesised node,
    under the session, with no reads. Dropping it would lose its child's reads;
    hanging the child straight off the session would claim a depth that is not
    true. A placeholder says the true thing: this agent exists and read
    nothing.
  * **A parent chain that never reaches the session.** A cycle, or a chain of
    parents that leads nowhere. It attaches under the session and is marked
    unresolved. A panel that redraws every second must not be able to spin.

Siblings are ordered by the id of their first read, which is the order a person
watching saw them start, so a new agent appears below the ones already there
rather than pushing into the middle of a frame being redrawn.

## Which agents there are, and where each hangs

`file_reads` answers that for every agent that has read something, and `logs`
answers it for the rest — an agent that has logged and not yet read. The reads
win wherever both speak, so the shape of the tree over a database with no
`logs` rows at all is the shape it always was, and adding the second source can
only add agents rather than move one.

That second source is what puts an agent on the panel in its first seconds. An
agent reads nothing until it has been told to do something, and until this it
was invisible for exactly that long — which is when a person watching a session
start is looking hardest.

Its parent comes from the same rows. `logs` carries the parent column too, and
an agent placed by it is placed by the same rules everything else is: an
unresolvable parent still hangs under the session with the `?`, and the cycle
walk still runs, over both sources at once, since a cycle among agents that
have read nothing is still a cycle.

## The skills beside each agent

The reads are one table; which skills an agent reached for is in the other one,
`logs`, on the `Skill Triggered` rows. They are joined here rather than in SQL,
on `agent_id` — see notes/features/telemetry/adrs/Two tables, folded in Python
rather than joined in SQL.md for why. The rule is one line: an agent's skills
are every distinct message on its own Skill Triggered rows, in the order it
first reached for each.

An agent can appear in one table and not the other, in both directions, and
neither is an error:

  * **Read files, triggered no skill.** The ordinary case. Its skills are the
    empty tuple, which the panel draws as nothing at all.
  * **Triggered a skill, read nothing.** It gets a node of its own, hung under
    whatever parent its `logs` rows claimed — see below. Its numbers print as
    `null`, because a `0` would claim the reads were measured and came to
    nothing.

A skill the harness loaded rather than anybody invoking it is shown the same
way as the rest. The SessionStart hook in .claude/hooks/ prints a ruleset
straight into context without going through the Skill tool, so nothing else
could ever see it; it writes its own Skill Triggered row instead, and that row
folds in here on the agent id like any other — see
notes/features/hook/adrs/A loaded skill is logged by the loader.md. The panel
therefore names those skills beside the main agent from the moment a session
opens, before it has reached for anything of its own.

What this still cannot show is a skill nothing logged: one of the slash
commands built into the claude binary, typed by hand. Nothing on disk names it,
so no road through the hook recognises it — see
notes/features/hook/adrs/A slash command is a skill only if one is on disk.md.

## The model each agent ran

`logs` answers that too, in its `model` column, and it is folded on `agent_id`
by the same rule and for the same reason as the skills — a third query rather
than a join. It is here rather than in the renderer because reducing an agent's
rows to one model is a judgement, the same kind as choosing between two claimed
parents, and because the session's totals need it: an agent is costed by the
one estimate its own model reads, so the sum cannot be taken without it. See
notes/features/telemetry/adrs/An agent is costed by the model it ran.md.

## How full each agent's context is

`logs` answers that too, in its `context_tokens` column, and it is the one
thing folded onto an agent that this module does not have to judge. A model or
a name is a fact about the agent, so two values are two claims and the rules
above pick between them; a context size is a measurement taken again on every
line, so the newest is simply the current one. `log_store.context_by_agent`
has therefore already reduced it to one row per agent, and all that happens
here is a lookup.

An agent absent from those rows keeps None, which the panel draws as `null`.
Three things reach here that way and none of them is an error: an agent whose
first turn is not on disk yet, an agent Claude Code started internally and gave
no transcript, and every row written before the column existed.

## The names beside each agent, and the session's own

`logs` answers that too, in its `agent_name` and `session_name` columns, folded
on `agent_id` by the same rule as the model and for the same reason — see
notes/features/logger/adrs/Session and agent names as columns.md for how the
two columns are filled.

The rule is the model's rule again: a row that named the thing beats a row that
did not, however late the silent one arrived, and between two rows that both
named it the later one wins. That is the same judgement, so it is the same
function — _outranks, told by a predicate which question it is answering.

Two absences reach here and both collapse to None, because a Node keeps only
the winning row and a marker printed as a name would read as a name. A NULL
means nobody spoke; UNKNOWN_AGENT_NAME and UNKNOWN_SESSION_NAME mean somebody
should have and did not — the distinction notes/Unknown log values.md draws. It
is a distinction for the log, where every row survives; the panel keeps one
value per agent, and neither absence gives it something to print.

The session's name is folded across every row of every agent rather than per
agent, because it is a fact about the session and not about whoever wrote the
row: a subagent's transcript_path points at the session's own transcript, so
any agent's rows answer for all of them. The ordinary session is nameless for
its first turn or two and named after that, which this fold reads as one row
outranking another rather than as a disagreement.
"""

import math
from collections import namedtuple

import model_family
from log_store import (MAIN_AGENT_ID, UNKNOWN_AGENT_NAME, UNKNOWN_SESSION_NAME,
                      UNRESOLVED_PARENT_MARKERS)

# Where a branch with no reads at all sorts among its siblings — see _order.
# An infinity rather than a large integer, so it stays last however many rows
# the table grows to.
_UNORDERED = math.inf

# The order a frame's families are reported in, so a footer's figures keep
# their places from one poll to the next. Sonnet first because it is the
# figure the estimate measures and opus is that times a constant, and UNKNOWN
# last because it qualifies the sonnet sum rather than adding a third.
_FAMILY_ORDER = (model_family.SONNET, model_family.OPUS, model_family.UNKNOWN)

# One agent, and everything under it.
#
# `totals` is the AgentTotals the store folded for it, or None for a
# synthesised node, which is an agent this knows exists only because something
# else named it as a parent or because it triggered a skill without reading
# anything. `unresolved` says the tree could not place this agent from what its
# rows claimed — a marker, a pre-migration NULL, or a chain that led nowhere —
# and is what the renderer paints its `?` from.
#
# `skills` is the names it reached for, oldest first, as a tuple — a tuple
# rather than a list so a Node stays hashable and two polls compare exactly,
# which is what lets the panel skip a redraw.
#
# `model` is what it logged as running, straight from the `model` column and
# not classified here: None when nothing said so, and the raw name otherwise,
# so a reader that wants to print `claude-opus-5` still can. model_family.of
# turns it into which of the two estimates in `totals` is this agent's own.
#
# `name` is what Claude Code calls this agent, or None when nothing named it —
# which for the main thread of an ordinary session is not a gap but a fact, the
# way a root agent has no parent. UNKNOWN_AGENT_NAME survives as itself, so the
# renderer can tell that absence apart from this one.
# `context` is how full this agent's window was when it was last measured, or
# None when nothing has measured it. Unlike every other field folded onto a
# Node it is a live figure rather than a claim, so it is the newest reading and
# not the best one — see _contexts_by_agent.
Node = namedtuple("Node", "agent_id totals children unresolved synthetic "
                          "skills model name context")

# One session. `main` is the main thread's own AgentTotals, or None when the
# main thread read nothing; `totals` is every agent's summed, which is not the
# same number and is shown beside it. `children` are the nodes directly under
# the session. `main_skills` is what the main thread itself reached for, held
# beside `main` because the session line draws both, and `main_model` is what
# it ran as, held there for the same reason. `session_name` is what the session
# is called — the name the session line pairs with `session_id`, not the main
# thread's own, which is the NULL every ordinary main thread carries.
Tree = namedtuple("Tree",
                  "session_id main children totals main_skills main_model "
                  "session_name main_context")

# One family's share of a session: what its agents' reads came to, and how
# many of those reads carried no estimate. The two travel together because the
# second is what says whether the first is the whole cost or a floor, and a
# count taken over the other family's reads would answer that wrongly.
#
# `tokens` is None when nothing on this side was measured at all — the same
# None AgentTotals uses, and never a zero.
Cost = namedtuple("Cost", "tokens unmeasured")

# A family nothing has been added to yet: nothing measured, nothing missing.
# The identity _add_cost folds from, so a family with no agents on it reads as
# the same `null` an agent whose every read was unmeasured does — the footer
# leaves it out entirely, on `families`, rather than printing that null.
_NOTHING = Cost(tokens=None, unmeasured=0)

# What a session's totals add up to, for the footer line. Kept apart from
# AgentTotals because it is a different thing: `agents` counts agents, and no
# single agent has one.
#
# `sonnet` and `opus` are Costs over two disjoint sets of agents, not two ways
# of costing the same reads: the first covers the agents that ran a
# sonnet-family model, the second the ones that ran opus. They do not add up
# to anything and are not meant to.
#
# `unmeasured` is the session's own count, across both, and is what a reader
# asking "how much of this session was measured" wants; each Cost carries its
# own for the figure beside it.
#
# `families` is which sides the frame actually has, as a tuple in a fixed
# order, and is what lets the footer of a session that ran one model print one
# figure. model_family.UNKNOWN appears in it when some agent never said what it
# ran: those agents are in the sonnet Cost, and the flag is what lets the
# footer say so rather than presenting the total as certain.
SessionTotals = namedtuple(
    "SessionTotals",
    "agents files unmeasured last_read_at families sonnet opus")


def build(session_id, rows, skill_rows=(), model_rows=(), name_rows=(),
          context_rows=(), agent_rows=()):
    """One session's per-agent rows, as a Tree.

    `rows` is what file_read_store.totals_by_agent returned: possibly several
    per agent, since it groups by the parent as well. Folding those is the
    first thing done here, because which parent an agent really has is a
    judgement and the store deliberately does not make it.

    `skill_rows` is what log_store.messages_by_agent returned for the
    Skill Triggered title, already one row per agent and skill. It defaults to
    empty so a caller that only has reads — an older test, a reader that does
    not care — still gets a tree, with no skills on it.

    `model_rows` is what log_store.models_by_agent returned, and is folded
    here for the same reason the parents are: an agent whose rows named two
    models has to be reduced to one, and which one wins is a judgement the
    store does not make. It defaults to empty too, which reads as every agent
    having said nothing — the tree still draws, with the estimate marked.

    `name_rows` is what log_store.names_by_agent returned, and is folded twice
    over the one list: once per agent for what each is called, and once across
    the whole list for what the session is called. Empty reads as nothing
    having been named, which draws as a tree of bare ids — the shape every
    frame had before the two columns existed.

    `context_rows` is what log_store.context_by_agent returned, already one row
    per agent, so it is turned into a lookup rather than folded. Empty reads as
    nothing having been measured, which draws a `null` on every line — the
    shape of a frame over a database written before the column existed.

    `agent_rows` is what log_store.agents_by_session returned: every agent that
    logged anything, and the parent each claimed. It is what puts an agent on
    the tree before it has read a file — the other four say what an agent is
    and this one says where it hangs. Folded here like the parents in `rows`
    and for the same reason. Empty reads as no agent being known from `logs`
    alone, which is the tree every caller got before this argument existed.
    """
    folded = _fold_by_agent(rows)
    skills = _skills_by_agent(skill_rows)
    models = _models_by_agent(model_rows)
    names = _names_by_agent(name_rows)
    contexts = _contexts_by_agent(context_rows)
    logged = _parents_by_agent(agent_rows)
    main = folded.pop(MAIN_AGENT_ID, None)
    children = _attach(folded, skills, models, names, contexts, logged)
    return Tree(session_id=session_id, main=main, children=children,
                totals=_session_totals(main, folded, models,
                                       _agents_drawn(children, main, logged)),
                main_skills=skills.get(MAIN_AGENT_ID, ()),
                main_model=models.get(MAIN_AGENT_ID),
                session_name=_session_name(name_rows),
                main_context=contexts.get(MAIN_AGENT_ID))


def combined_totals(trees):
    """Several sessions' totals folded into one, for a footer covering them all.

    Kept here rather than in the renderer because it is the same fold
    _session_totals already does one level down, and it has to obey the same
    two rules: _add, where a None means "not measured" rather than "measured as
    nothing" and never swallows the measured half, and _latest for the clock,
    which is the most recent read anywhere on the frame. A second copy of those
    rules in the formatter is how the two come to disagree.

    `agents` sums each session's own count. Two sessions never share an agent —
    an agent id belongs to the session that spawned it — so the sum is a count
    of distinct agents rather than an overestimate.

    The two token sums stay apart the whole way up. Each session already split
    its agents by family, and adding a sonnet sum to an opus one would put back
    exactly the double count the split exists to remove; `families` is the
    union, so a frame is mixed as soon as any one session on it is.
    """
    agents = files = unmeasured = 0
    sonnet = opus = _NOTHING
    last_read_at = None
    families = []
    for tree in trees:
        totals = tree.totals
        agents += totals.agents
        files += totals.files
        unmeasured += totals.unmeasured
        sonnet = _add_cost(sonnet, totals.sonnet)
        opus = _add_cost(opus, totals.opus)
        last_read_at = _latest(last_read_at, totals.last_read_at)
        families.extend(totals.families)
    return SessionTotals(agents=agents, files=files, unmeasured=unmeasured,
                         last_read_at=last_read_at,
                         families=_ordered_families(families),
                         sonnet=sonnet, opus=opus)


def flatten(tree):
    """The tree as [(depth, Node)], depth first, the way it is drawn.

    Depth 0 is a direct child of the session; the session's own line is not a
    Node and is not in here, since it has no agent id of its own to draw.
    """
    lines = []
    for node in tree.children:
        _walk(node, 0, lines)
    return lines


def agents(tree):
    """Every Node in the tree, in the same order flatten gives them.

    What the click-through page lists. The session's own line is not among
    them, for the same reason it is not in flatten.
    """
    return [node for _, node in flatten(tree)]


def skill_names(tree):
    """Every distinct skill the session reached for, in first-use order.

    Distinct across the whole session rather than per agent: two agents that
    both loaded `notes` loaded one skill between them, which is what the
    panel's footer and the page's heading both count.

    The main thread's come first because the session line is drawn first, and
    each agent's follow in the order they are drawn — so the list reads the way
    the frame above it does.
    """
    seen = []
    for name in tree.main_skills:
        if name not in seen:
            seen.append(name)
    for node in agents(tree):
        for name in node.skills:
            if name not in seen:
                seen.append(name)
    return tuple(seen)


def parent_ids(tree):
    """{agent id: the id of the agent it was drawn under, or None}.

    The page names each agent's parent in full, and after the rules above that
    is not always what the agent's own rows claimed — an agent whose claimed
    parent was a marker is drawn under the session, and saying so is more
    honest than repeating the claim.
    """
    parents = {}
    for node in tree.children:
        _collect_parents(node, None, parents)
    return parents


def _skills_by_agent(skill_rows):
    """{agent id: (skill, ...)}, each agent's in the order it first used them.

    The store already grouped by agent and message and ordered by first use, so
    this only has to keep that order while collecting — which is what makes the
    result deterministic across polls, and so what lets equal polls skip a
    redraw. A tuple rather than a list, so a Node holding one compares and
    hashes.
    """
    collected = {}
    for row in skill_rows:
        collected.setdefault(row.agent_id, []).append(row.message)
    return {agent_id: tuple(names) for agent_id, names in collected.items()}


def _models_by_agent(model_rows):
    """{agent id: the one model it ran as}, from everything its rows said.

    An agent usually says one thing on every row and this is a rename. It says
    two when its rows disagree: a pre-migration NULL before the column existed
    and a real name after, or a spawn whose model nothing observed until a
    later event carried it.

    A row that names a model beats one that does not, whichever came later.
    NULL and UNKNOWN_MODEL are both "nothing observed" — the two halves of the
    distinction in notes/Unknown log values.md — and an answer outranks the
    absence of one however late it arrived. Between two rows that both name a
    model, or neither does, the later row wins: an agent's model does not
    change under it, so a disagreement is one of the two rows being wrong about
    it, and the later one saw more.
    """
    return {agent_id: row.model
            for agent_id, row in _best_per_agent(model_rows,
                                                 _names_a_model).items()}


def _parents_by_agent(agent_rows):
    """{agent id: the one parent it claimed}, from everything its rows said.

    Settled by the same rule as its model and its name, and for the same
    reason: an agent's parent does not change under it, so two claims are one
    of the rows being wrong. A row naming a real parent — or MAIN_AGENT_ID,
    which names the session — beats one carrying a marker or a NULL however
    late the marker arrived, because those two say nothing rather than
    something else. Between two rows that both name one, the later wins.

    That is `_merge`'s rule for the parent on a read row, stated once more over
    the `logs` side. Ordered by the agent first heard from, which is the order
    the query hands them over in and the order _attach roots them in.
    """
    return {agent_id: row.parent_agent_id
            for agent_id, row in _best_per_agent(agent_rows,
                                                 _names_a_parent).items()}


def _names_a_parent(row):
    """Whether this row said anything about where its agent hangs."""
    return not _is_unplaceable(row.parent_agent_id)


def _contexts_by_agent(context_rows):
    """{agent id: how full its context was}, straight off the rows.

    A lookup and not a fold, which is what makes this the shortest of the four
    and is the whole point of AgentContext: the store hands over one row per
    agent because there is nothing to settle. A measurement supersedes the one
    before it rather than disagreeing with it, so `_outranks` has no question
    to answer here.

    An agent nothing measured is absent rather than present with a None, the
    same shape _names_by_agent leaves. A Node fills the gap in with None, and
    the panel prints `null` — never a zero, which would claim a window with
    nothing in it.
    """
    return {row.agent_id: row.context_tokens for row in context_rows}


def _names_by_agent(name_rows):
    """{agent id: what it is called}, from everything its rows said.

    The same fold _models_by_agent does and by the same rule: a row that names
    the agent beats one that does not, whichever came later, and between two
    rows that both name it the later one wins. What "does not name it" covers
    is the pair notes/Unknown log values.md draws — a NULL from before the
    column existed or from a writer that said nothing, and UNKNOWN_AGENT_NAME
    from a spawn whose payload carried neither a name nor an agent type.

    An agent whose rows never named it is absent from the result rather than
    present with a None. The main thread of an ordinary session is the ordinary
    case of that, and it is a fact about the agent rather than a gap — see
    notes/features/logger/adrs/Session and agent names as columns.md.
    """
    return {agent_id: row.agent_name
            for agent_id, row in _best_per_agent(name_rows,
                                                 _names_an_agent).items()}


def _session_name(name_rows):
    """What the session is called, from every row any of its agents wrote.

    Folded across the whole list rather than per agent, because session_name
    holds the same value at every depth — a subagent's transcript_path points
    at the session's own, so one read answers for all of them.

    The same rule again, one level up: a row that names the session beats one
    that does not, and the later of two that agree on that much wins. The case
    it is really for is the ordinary one — a session is nameless until Claude
    Code has generated a title for it, so its first rows carry
    UNKNOWN_SESSION_NAME and everything after them the name, and a panel
    watching a session live sees exactly that switch.

    None when nothing named it, which draws as a bare session id.
    """
    chosen = None
    for row in name_rows:
        if chosen is None or _outranks(row, chosen, _names_a_session):
            chosen = row
    return None if chosen is None else _named_or_none(chosen.session_name,
                                                      UNKNOWN_SESSION_NAME)


def _best_per_agent(rows, names_it):
    """{agent id: the one row of its that says the most}, by _outranks."""
    chosen = {}
    for row in rows:
        current = chosen.get(row.agent_id)
        if current is None or _outranks(row, current, names_it):
            chosen[row.agent_id] = row
    return chosen


def _outranks(row, current, names_it):
    """Whether `row`'s value should replace the one already chosen.

    `names_it` says whether a row answered the question at all. An answer
    outranks the absence of one however late the absence arrived, because the
    two are not disagreeing — one of them never spoke. Between two rows that
    both answered, or neither did, the later row wins: none of these facts
    changes under an agent, so a disagreement is one of the two rows being
    wrong and the later one saw more.
    """
    named, was_named = names_it(row), names_it(current)
    if named != was_named:
        return named
    return row.last_id > current.last_id


def _names_a_model(row):
    return model_family.of(row.model) != model_family.UNKNOWN


def _names_an_agent(row):
    return _named_or_none(row.agent_name, UNKNOWN_AGENT_NAME) is not None


def _names_a_session(row):
    return _named_or_none(row.session_name, UNKNOWN_SESSION_NAME) is not None


def _named_or_none(name, marker):
    """The name, or None for the two ways a row can carry none of one.

    A NULL and the marker are the two halves of the distinction in
    notes/Unknown log values.md — nobody spoke, and somebody should have. They
    are one thing to a fold picking the best row, and the tree keeps only the
    winner, so both collapse to None here rather than the marker reaching the
    frame as a name to print.
    """
    return None if name is None or name == marker else name


def _fold_by_agent(rows):
    """Several rows per agent, folded to one. Insertion ordered by first read.

    Counts sum across the groups, because every group is that agent's reads
    whatever it said about its parent. The parent is taken from the group whose
    last read is most recent: a claim that could not be resolved early in a
    session and was resolved later should read as resolved, not as both.
    """
    folded = {}
    for row in rows:
        existing = folded.get(row.agent_id)
        folded[row.agent_id] = row if existing is None else _merge(
            existing, row)
    return folded


def _merge(existing, row):
    later = row if _is_later(row, existing) else existing
    return existing._replace(
        parent_agent_id=later.parent_agent_id,
        files=existing.files + row.files,
        sonnet_tokens=_add(existing.sonnet_tokens, row.sonnet_tokens),
        opus_tokens=_add(existing.opus_tokens, row.opus_tokens),
        unmeasured=existing.unmeasured + row.unmeasured,
        first_id=min(existing.first_id, row.first_id),
        last_read_at=_latest(existing.last_read_at, row.last_read_at))


def _is_later(row, existing):
    """Whether row's last read came after existing's.

    Falls back to the higher first_id when neither carries a timestamp, so two
    groups always order deterministically rather than by dict chance.
    """
    if row.last_read_at is None:
        return False
    if existing.last_read_at is None:
        return True
    if row.last_read_at != existing.last_read_at:
        return row.last_read_at > existing.last_read_at
    return row.first_id > existing.first_id


def _add(left, right):
    """Two sums added, where either may be None for "not measured".

    None plus a number is that number: the gap is already counted in
    `unmeasured`, and swallowing the measured half would lose what was known.
    None plus None stays None, since nothing on either side was measured.
    """
    if left is None:
        return right
    if right is None:
        return left
    return left + right


def _latest(left, right):
    if left is None:
        return right
    if right is None:
        return left
    return max(left, right)


def _attach(folded, skills, models, names, contexts, logged=None):
    """Every agent hung under its parent; the session's own children returned.

    Two sources say where an agent hangs, and they are asked in that order. A
    `file_reads` row is preferred where there is one: it is the same claim, and
    keeping the reads authoritative means a tree over a database with no `logs`
    rows at all is the tree it always was. `logged` — what `logs` said, from
    _parents_by_agent — covers the rest, which is every agent that has logged
    something and read nothing yet. That is most agents for their first few
    seconds, and it is why one shows up on the panel at all before it reads.

    The main thread is not among them: it is popped off in build, and its own
    skills go on the session line, which is not a node.

    Placement is one pass over the merged claims, but `children` is seeded from
    all of them first, because a parent may be met after its child and an
    _ensure that met it early would root it twice.

    An agent named as a parent by something that did read, and never heard from
    itself, still reaches _ensure and still hangs under the session — that case
    is the one thing `logs` cannot help with, since an agent that logged
    nothing has no rows to ask.
    """
    parent_of = _claimed_parents(folded, logged)
    children = {agent_id: [] for agent_id in parent_of}
    unresolved = set()
    roots = []
    for agent_id, claimed in parent_of.items():
        parent_id = _placeable_parent(claimed)
        if parent_id is None:
            if _is_unplaceable(claimed):
                unresolved.add(agent_id)
            roots.append(agent_id)
        elif _reaches_session(agent_id, parent_of):
            _ensure(children, parent_id, roots)
            children[parent_id].append(agent_id)
        else:
            unresolved.add(agent_id)
            roots.append(agent_id)
    for agent_id in skills:
        if agent_id != MAIN_AGENT_ID:
            _ensure(children, agent_id, roots)
    return _nodes_for(_ordered(roots, folded, children), folded, children,
                      unresolved, skills, models, names, contexts)


def _claimed_parents(folded, logged):
    """{agent id: the parent it claimed}, reads first and `logs` for the rest.

    Insertion ordered: every agent that read, in first-read order, then every
    agent known only from `logs`, in the order it was first heard from. That
    order is what breaks the tie between two branches _order cannot separate,
    since a branch with no reads has no read id to sort by.
    """
    parent_of = {agent_id: row.parent_agent_id
                 for agent_id, row in folded.items()}
    for agent_id, parent_agent_id in (logged or {}).items():
        if agent_id != MAIN_AGENT_ID and agent_id not in parent_of:
            parent_of[agent_id] = parent_agent_id
    return parent_of


def _placeable_parent(parent_agent_id):
    """The parent this agent can actually be hung under, or None.

    None for the main thread's own children — their parent is the session,
    which is the root and not a node — and for every agent whose parent cannot
    be named at all.
    """
    if _is_unplaceable(parent_agent_id) or parent_agent_id == MAIN_AGENT_ID:
        return None
    return parent_agent_id


def _is_unplaceable(parent_agent_id):
    """Whether this parent value names no agent: a marker, or a NULL.

    A NULL on an agent that is not the main thread is a row written before the
    column existed. It says nothing about lineage, which is the same as what a
    marker says, so it is treated the same way — and marked, so the panel does
    not present a guess as a fact.
    """
    return (parent_agent_id is None
            or parent_agent_id in UNRESOLVED_PARENT_MARKERS)


def _reaches_session(agent_id, parent_of):
    """Whether following this agent's parents ends at the session.

    A visited set rather than a depth limit: a cycle is the case this exists
    for, and a cycle of any length has to terminate the walk rather than only a
    long one. A parent naming an agent nothing is known about also ends the
    walk — that agent is synthesised directly under the session, so the chain
    does reach it.

    Walked over every claim the tree has, the `logs` ones included, and not
    over the reads alone. A cycle among agents that have read nothing is still
    a cycle, and the reads on their own would not see it.
    """
    seen = {agent_id}
    current = parent_of[agent_id]
    while True:
        if _is_unplaceable(current) or current == MAIN_AGENT_ID:
            return True
        if current in seen:
            return False
        if current not in parent_of:
            return True
        seen.add(current)
        current = parent_of[current]


def _ensure(children, agent_id, roots):
    """Make room for an agent nothing has claimed a parent for.

    Two things reach here: an agent named as a parent by something that did
    read, and an agent seen only on a Skill Triggered row by a caller that
    passed no `logs` parents. Both join the session's own children rather than
    hanging off whatever a row would have said, because neither is in
    _claimed_parents — and that is the only place this knows a parent from.

    An agent that logged is not one of them any more. It claims a parent of its
    own now, and _attach hangs it there.
    """
    if agent_id not in children:
        children[agent_id] = []
        roots.append(agent_id)


def _nodes_for(agent_ids, folded, children, unresolved, skills, models, names,
               contexts):
    """Ids to Nodes, children first, in first-read order at every level."""
    built = []
    for agent_id in agent_ids:
        built.append(Node(
            agent_id=agent_id,
            totals=folded.get(agent_id),
            children=_nodes_for(
                _ordered(children[agent_id], folded, children),
                folded, children, unresolved, skills, models, names,
                contexts),
            unresolved=agent_id in unresolved,
            synthetic=agent_id not in folded,
            skills=skills.get(agent_id, ()),
            model=models.get(agent_id),
            name=names.get(agent_id),
            context=contexts.get(agent_id)))
    return built


def _ordered(agent_ids, folded, children):
    """Siblings, oldest branch first."""
    return sorted(agent_ids,
                  key=lambda agent_id: _order(agent_id, folded, children))


def _order(agent_id, folded, children):
    """The id of the first read anywhere in this agent's branch.

    A synthesised agent has no reads of its own to order by, so it sorts by the
    first read of whatever is under it — which is when that branch of the
    session actually started.

    A branch with no reads anywhere in it — an agent known only from a Skill
    Triggered row — sorts last rather than first. Its `logs` id cannot be
    compared with the `file_reads` ids every other agent is ordered by: they
    are two sequences over two tables, and a number from one says nothing about
    where it falls in the other. Last is the honest place for an agent whose
    start time this cannot compare, and it keeps such an agent from appearing
    above one that demonstrably started before it.
    """
    row = folded.get(agent_id)
    ids = [] if row is None else [row.first_id]
    ids.extend(_order(child, folded, children)
               for child in children.get(agent_id, ()))
    return min(ids) if ids else _UNORDERED


def _walk(node, depth, lines):
    lines.append((depth, node))
    for child in node.children:
        _walk(child, depth + 1, lines)


def _collect_parents(node, parent_id, parents):
    parents[node.agent_id] = parent_id
    for child in node.children:
        _collect_parents(child, node.agent_id, parents)


def _agents_drawn(children, main, logged):
    """How many agents the frame will put a line on, for the footer to say.

    Lines rather than readers. An agent that has logged and read nothing is a
    row on the tree now, and a footer counting only the ones with reads would
    say "0 agents" under a frame showing two — which is the number a person
    watching a session start would see for its first few seconds.

    The session line is the main thread's, so it counts whenever the main
    thread has done anything at all: read, or merely logged.
    """
    counted = _count_nodes(children)
    if main is not None or MAIN_AGENT_ID in logged:
        counted += 1
    return counted


def _count_nodes(nodes):
    """Every node in these branches, at every depth."""
    return sum(1 + _count_nodes(node.children) for node in nodes)


def _session_totals(main, folded, models, agents):
    """Every agent's reads summed, the main thread's included.

    The number beside the tree rather than on the session line: the session
    line carries the main thread's own reads, and a reader who sees 142 there
    while the session read 194 needs both to be visible at once.

    Each agent contributes the one estimate its own model reads, so a session
    of one model has one sum and the other stays None. Summing both columns
    over every agent — which is what this did before there was a model to ask —
    costs the same reads twice over and gives a total no session ever paid.

    An agent that never said what it ran is counted in the sonnet sum, because
    that is the figure the estimate measured, and puts model_family.UNKNOWN in
    `families` so the footer can mark it.

    `agents` is handed in rather than taken from `rows`, because the count on
    the footer answers a different question from the sums beside it: how many
    agents are on the frame, not how many of them read anything. See
    _agents_drawn.
    """
    rows = list(folded.items()) + ([] if main is None
                                   else [(MAIN_AGENT_ID, main)])
    sonnet = opus = _NOTHING
    files = unmeasured = 0
    last_read_at = None
    families = []
    for agent_id, row in rows:
        family = model_family.of(models.get(agent_id))
        families.append(family)
        files += row.files
        unmeasured += row.unmeasured
        if family == model_family.OPUS:
            opus = _add_cost(opus, Cost(row.opus_tokens, row.unmeasured))
        else:
            sonnet = _add_cost(sonnet, Cost(row.sonnet_tokens,
                                            row.unmeasured))
        last_read_at = _latest(last_read_at, row.last_read_at)
    return SessionTotals(agents=agents, files=files, unmeasured=unmeasured,
                         last_read_at=last_read_at,
                         families=_ordered_families(families),
                         sonnet=sonnet, opus=opus)


def _add_cost(left, right):
    """Two families' shares added, each keeping its own unmeasured count.

    The count is what makes a figure read as a floor rather than the whole
    cost, so it has to be the count of the reads that figure is over. Adding
    the session's whole count to one family would put a `+` on a total nothing
    was missing from.
    """
    return Cost(_add(left.tokens, right.tokens),
                left.unmeasured + right.unmeasured)


def _ordered_families(families):
    """The distinct families seen, in one fixed order however they arrived.

    A tuple in a declared order rather than the order the agents happened to
    fold in: the footer reads off this, and a footer whose two figures swapped
    places between polls would be unreadable for exactly the reason the number
    columns are measured across the whole frame.
    """
    return tuple(family for family in _FAMILY_ORDER if family in families)
