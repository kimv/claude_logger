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
(see [[markingMainAgent]]), and rows written before `file_reads` had a
parent column at all hold NULL there, so the extra test would fail on precisely
the old data it looks like it is guarding.

Four cases put an agent somewhere other than under its named parent, and each
of them is a fact about the session rather than an error:

  * **A parent that is one of log_values.UNRESOLVED_PARENT_MARKERS.** The agent
    has a parent; the lineage map could not name it. It attaches directly under
    the session, which is log_format._depth's rule and its reasoning: per
    notes/unknownLogValues.md the dominant cause is a subagent Claude Code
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
notes/features/hook/adrs/loaderLogsSkill.md. The panel
therefore names those skills beside the main agent from the moment a session
opens, before it has reached for anything of its own.

What this still cannot show is a skill nothing logged: one of the slash
commands built into the claude binary, typed by hand. Nothing on disk names it,
so no road through the hook recognises it — see
notes/features/hook/adrs/slashCommandIsSkill.md.

## What the rows claim, and which claim wins

The model each agent ran, its name, its parent and the session's own name are
each carried by several rows that disagree, and every one of them has to be one
value before a tree can be built. Settling that is agent_claims.py's — one
precedence rule, applied to both tables, rather than the four prose copies of
it that used to sit here. What arrives is one answer per agent per question, so
the only judgements left below are about shape: where an agent hangs, in what
order its siblings are drawn, and what the session's line adds up to.

Two of the five are worth knowing about from here. A context size is a
measurement rather than a claim, so it is a lookup and not a fold — and an
agent nothing measured is absent from it, which a Node fills in as None and the
panel draws as `null`, never a zero. And the session's name is folded across
every row of every agent rather than per agent, because a subagent's
transcript_path points at the session's own transcript, so any agent's rows
answer for all of them.

"""

import math
from collections import namedtuple

import agent_claims
import model_family
from log_values import MAIN_AGENT_ID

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


def build(session_id, poll):
    """One session's per-agent rows, as a Tree.

    `poll` is a session_poll.SessionPoll — one tick, with each of its lists
    named. Six of its seven are read here. `reads` is not: the tree arranges
    agents, and a list of individual reads is not an arrangement but detail
    hung off the agents once they are placed, which is the page's business.

    What each of those lists claims is settled first, in one call, by
    agent_claims.settled — so nothing below has to choose between two rows.
    The main thread comes out of the totals before anything is attached,
    because it is the root line rather than a node under one.
    """
    facts = agent_claims.settled(poll)
    main, folded = agent_claims.split_main_thread(facts.totals)
    children = _attach(folded, facts)
    return Tree(session_id=session_id, main=main, children=children,
                totals=_session_totals(main, folded, facts.models,
                                       _agents_drawn(children, main,
                                                     facts.parents)),
                main_skills=facts.skills.get(MAIN_AGENT_ID, ()),
                main_model=facts.models.get(MAIN_AGENT_ID),
                session_name=facts.session_name,
                main_context=facts.contexts.get(MAIN_AGENT_ID))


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
        last_read_at = agent_claims.latest(last_read_at, totals.last_read_at)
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
    for _, node in flatten(tree):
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


def _attach(folded, facts):
    """Over fifteen lines: one placement decision, four branches, shared state.

    Every agent hung under its parent; the session's own children returned.
    Split, the decision stops being readable in one place, which is the
    property that makes a delicate function safe to change.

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
    parent_of = _claimed_parents(folded, facts.parents)
    children = {agent_id: [] for agent_id in parent_of}
    unresolved = set()
    roots = []
    for agent_id, claimed in parent_of.items():
        parent_id = _placeable_parent(claimed)
        if parent_id is None:
            if agent_claims.is_unplaceable(claimed):
                unresolved.add(agent_id)
            roots.append(agent_id)
        elif _reaches_session(agent_id, parent_of):
            _ensure(children, parent_id, roots)
            children[parent_id].append(agent_id)
        else:
            unresolved.add(agent_id)
            roots.append(agent_id)
    for agent_id in facts.skills:
        if agent_id != MAIN_AGENT_ID:
            _ensure(children, agent_id, roots)
    return _nodes_for(_ordered(roots, folded, children), folded, children,
                      unresolved, facts)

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
    if agent_claims.is_unplaceable(parent_agent_id) or parent_agent_id == MAIN_AGENT_ID:
        return None
    return parent_agent_id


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
        if agent_claims.is_unplaceable(current) or current == MAIN_AGENT_ID:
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


def _nodes_for(agent_ids, folded, children, unresolved, facts):
    """Ids to Nodes, children first, in first-read order at every level."""
    built = []
    for agent_id in agent_ids:
        built.append(Node(
            agent_id=agent_id,
            totals=folded.get(agent_id),
            children=_nodes_for(_ordered(children[agent_id], folded, children),
                                folded, children, unresolved, facts),
            unresolved=agent_id in unresolved,
            synthetic=agent_id not in folded,
            skills=facts.skills.get(agent_id, ()),
            model=facts.models.get(agent_id),
            name=facts.names.get(agent_id),
            context=facts.contexts.get(agent_id)))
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
        last_read_at = agent_claims.latest(last_read_at, row.last_read_at)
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
    return Cost(agent_claims.add(left.tokens, right.tokens),
                left.unmeasured + right.unmeasured)


def _ordered_families(families):
    """The distinct families seen, in one fixed order however they arrived.

    A tuple in a declared order rather than the order the agents happened to
    fold in: the footer reads off this, and a footer whose two figures swapped
    places between polls would be unreadable for exactly the reason the number
    columns are measured across the whole frame.
    """
    return tuple(family for family in _FAMILY_ORDER if family in families)
