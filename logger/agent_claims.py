"""What a session's rows claim about each agent, settled to one answer each.

Every agent is described by several rows and the rows disagree. An agent's
model, its name, its parent and the name of the session it is in are each asked
of every row that carries them, and each has to come out as one value before a
tree can be built — so this is where the disagreements are settled, and
session_tree.py takes a settled answer rather than a list to fold.

**One precedence rule, and it is `outranks`.** A row that answered the question
beats a row that did not, however late the silence arrived, because the two are
not disagreeing — one of them never spoke. Between two rows that both answered,
or neither did, the later row wins: none of these facts changes under an agent,
so a disagreement is one of the two rows being wrong about it, and the later one
saw more. What "did not answer" covers is the pair notes/unknownLogValues.md
draws — a NULL, which is nobody spoke, and a marker, which is somebody should
have and did not. They are one thing to a fold picking the best row.

That rule was written four times in prose, once beside each fold, and the two
sides of it had drifted: the `logs` fold preferred a row that named a parent,
and the `file_reads` fold took whichever group read last whether it named one
or not — so an agent whose claim resolved early and failed later read as
unresolved from its reads and as placed from its logs. Both call `outranks`
now, and what differs between them is only which row is *later*, because the
two tables count in different sequences: `file_reads` groups carry a timestamp
and a first id, `logs` rows carry a last id. Each ordering is named, and neither
restates the rule.

**Which row is later is not the same question as which answered.** Keeping them
apart is what lets one rule serve both tables, and it is why the two orderings
are separate functions rather than a flag.

`AgentFacts` is the whole of it as one record — the folded read totals plus the
six lookups and the session's name. A bundle rather than six returns, because
every one of them is a `{agent id: something}` map and four of the six are maps
of strings: two swapped at a call site built a plausible tree and raised
nothing, which is the same reason session_poll.SessionPoll exists.
"""

from collections import namedtuple

import agent_lineage
import file_read_store
import model_family
from log_values import (MAIN_AGENT_ID, UNKNOWN_AGENT_NAME, UNKNOWN_EFFORT,
                        UNKNOWN_SESSION_NAME)

# Everything one tick of a session says about its agents, each question already
# answered. `totals` is one row per agent, the reads folded across the groups
# the store returned; the five lookups beside it are keyed by agent id and hold
# what to hang on that agent; `parents` is what `logs` said, which places an
# agent that has logged and not yet read.
#
# An agent absent from a lookup is an agent nothing said that about — the tree
# fills the gap with None rather than the lookup holding one, so "not measured"
# and "measured as nothing" stay different answers.
#
# `session_name` is not per agent: session_name holds the same value at every
# depth, because a subagent's transcript_path points at the session's own, so
# one fold across every row answers for all of them.
AgentFacts = namedtuple(
    "AgentFacts",
    "totals skills models efforts names contexts parents session_name")


def settled(poll):
    """Everything one tick claims about its agents, each question answered once.

    `poll` is a session_poll.SessionPoll. Seven of its eight lists are read; the
    eighth, `reads`, is individual reads and is the page's business rather than
    the tree's.
    """
    return AgentFacts(
        totals=read_totals(poll.read_totals),
        skills=skills_by_agent(poll.skills),
        models=models_by_agent(poll.models),
        efforts=efforts_by_agent(poll.efforts),
        names=names_by_agent(poll.names),
        contexts=contexts_by_agent(poll.contexts),
        parents=parents_by_agent(poll.agents),
        session_name=session_name(poll.names))


def split_main_thread(totals):
    """(the main thread's own totals or None, every subagent's).

    The main thread is taken out because it is the root line rather than a node
    under one — see notes/features/telemetry/adrs/orphanAgentPlacement.md — and
    it is found by its id and by nothing else, never by also requiring a NULL
    parent, since every row written before `file_reads` had that column holds
    NULL in it.
    """
    return (totals.get(MAIN_AGENT_ID),
            {agent_id: row for agent_id, row in totals.items()
             if agent_id != MAIN_AGENT_ID})


def outranks(row, current, names_it, is_later):
    """Whether `row`'s answer should replace the one already chosen.

    The one precedence rule. `names_it` says whether a row answered at all and
    `is_later` orders two rows that both did — the module docstring has the
    reasoning, and it is not repeated at the call sites.
    """
    named, was_named = names_it(row), names_it(current)
    if named != was_named:
        return named
    return is_later(row, current)


def later_log_row(row, current):
    """Which of two `logs` rows for one agent came second."""
    return row.last_id > current.last_id


def later_read_group(row, current):
    """Which of two `file_reads` groups for one agent read last.

    A group carrying no timestamp never outranks one already chosen, so the
    first the store handed over stays — deterministic because the store orders
    its groups, not because a timestamp settled it. Between two carrying the
    same timestamp the higher first id wins.
    """
    if row.last_read_at is None:
        return False
    if current.last_read_at is None:
        return True
    if row.last_read_at != current.last_read_at:
        return row.last_read_at > current.last_read_at
    return row.first_id > current.first_id


def best_per_agent(rows, names_it):
    """{agent id: the one row of its that says the most}, by `outranks`."""
    chosen = {}
    for row in rows:
        current = chosen.get(row.agent_id)
        if current is None or outranks(row, current, names_it, later_log_row):
            chosen[row.agent_id] = row
    return chosen


def skills_by_agent(skill_rows):
    """{agent id: (skill, ...)}, each agent's in the order it first used them.

    Not a fold and not settled: an agent reaching for two skills is not two
    claims about one thing. The store already grouped by agent and message and
    ordered by first use, so this only has to keep that order while collecting —
    which is what makes the result deterministic across polls, and so what lets
    equal polls skip a redraw. A tuple rather than a list, so a Node holding one
    compares and hashes.
    """
    collected = {}
    for row in skill_rows:
        collected.setdefault(row.agent_id, []).append(row.message)
    return {agent_id: tuple(names) for agent_id, names in collected.items()}


def models_by_agent(model_rows):
    """{agent id: the one model it ran as}, from everything its rows said.

    An agent usually says one thing on every row and this is a rename. It says
    two when its rows disagree: a pre-migration NULL before the column existed
    and a real name after, or a spawn whose model nothing observed until a later
    event carried it.
    """
    return {agent_id: row.model
            for agent_id, row in best_per_agent(model_rows,
                                                names_a_model).items()}


def efforts_by_agent(effort_rows):
    """{agent id: the one effort it ran at}, from everything its rows said.

    Exactly models_by_agent's shape, over the other column
    notes/features/logger/adrs/modelEffortColumns.md put on every row, and
    settled by the same `outranks`. It says two things when a subagent's early
    rows carried UNKNOWN_EFFORT — nothing had observed the child yet — and its
    later ones the real value.

    The value survives as the row stored it, the way names_by_agent leaves an
    agent's own: NO_EFFORT is a fact about a model that takes no effort
    parameter, and it has to stay tellable from the marker that means nobody
    looked. Which of those a renderer prints is the renderer's call.
    """
    return {agent_id: row.effort
            for agent_id, row in best_per_agent(effort_rows,
                                                names_an_effort).items()}


def names_by_agent(name_rows):
    """{agent id: what it is called}, exactly as the winning row stored it.

    The two absences are *not* collapsed here, unlike in `session_name` below:
    a NULL stays None and UNKNOWN_AGENT_NAME stays itself, so a renderer can
    tell "nothing named it" from "something looked and found nothing". Only the
    predicate that picks the winner treats them alike. An unnamed main thread is
    the ordinary case of the first, and it is a fact about the agent rather than
    a gap — see notes/features/logger/adrs/sessionAgentNameColumns.md.
    """
    return {agent_id: row.agent_name
            for agent_id, row in best_per_agent(name_rows,
                                                names_an_agent).items()}


def parents_by_agent(agent_rows):
    """{agent id: the one parent it claimed}, from everything its rows said.

    The `logs` half of where an agent hangs. `read_totals` below settles the
    `file_reads` half by the same rule, which is the point of there being one
    rule: the two tables carry the same parent column and used to answer
    differently.
    """
    return {agent_id: row.parent_agent_id
            for agent_id, row in best_per_agent(agent_rows,
                                                names_a_parent).items()}


def contexts_by_agent(context_rows):
    """{agent id: how full its context was}, straight off the rows.

    A lookup and not a fold, which is why it is the shortest here: the store
    hands over one row per agent because there is nothing to settle. A
    measurement supersedes the one before it rather than disagreeing with it, so
    `outranks` has no question to answer.

    An agent nothing measured is absent rather than present with a None, the
    same shape `names_by_agent` leaves. A Node fills the gap in with None, and
    the panel prints `null` — never a zero, which would claim a window with
    nothing in it.
    """
    return {row.agent_id: row.context_tokens for row in context_rows}


def session_name(name_rows):
    """What the session is called, from every row any of its agents wrote.

    The case it is really for is the ordinary one: a session is nameless until
    Claude Code has generated a title for it, so its first rows carry
    UNKNOWN_SESSION_NAME and everything after them the name, and a panel
    watching a session live sees exactly that switch.

    None when nothing named it, which draws as a bare session id.
    """
    chosen = None
    for row in name_rows:
        if chosen is None or outranks(row, chosen, names_a_session,
                                      later_log_row):
            chosen = row
    return None if chosen is None else named_or_none(chosen.session_name,
                                                     UNKNOWN_SESSION_NAME)


def read_totals(rows):
    """Several `file_reads` groups per agent, folded to one row each.

    Insertion ordered by first read. The store groups by the parent as well as
    the agent, so an agent that claimed two parents arrives as two groups; which
    parent it really has is a judgement the store deliberately does not make.
    """
    folded = {}
    for row in rows:
        existing = folded.get(row.agent_id)
        folded[row.agent_id] = row if existing is None else _merge(existing,
                                                                  row)
    return folded


def _merge(existing, row):
    """Two of one agent's read groups as one AgentTotals.

    Counts sum across the groups, because every group is that agent's reads
    whatever it said about its parent. The parent is the one `outranks` picks,
    which is the same rule `parents_by_agent` applies to the `logs` side.
    """
    parent = (row if outranks(row, existing, names_a_parent, later_read_group)
              else existing).parent_agent_id
    return file_read_store.AgentTotals(
        agent_id=existing.agent_id,
        parent_agent_id=parent,
        files=existing.files + row.files,
        sonnet_tokens=add(existing.sonnet_tokens, row.sonnet_tokens),
        opus_tokens=add(existing.opus_tokens, row.opus_tokens),
        unmeasured=existing.unmeasured + row.unmeasured,
        first_id=min(existing.first_id, row.first_id),
        last_read_at=latest(existing.last_read_at, row.last_read_at))


def add(left, right):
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


def latest(left, right):
    if left is None:
        return right
    if right is None:
        return left
    return max(left, right)


def names_a_parent(row):
    """Whether this row said anything about where its agent hangs."""
    return not agent_lineage.is_unplaceable(row.parent_agent_id)


def names_a_model(row):
    return model_family.of(row.model) != model_family.UNKNOWN


def names_an_effort(row):
    """Whether this row said anything about what its agent ran at.

    NO_EFFORT counts as an answer and only the marker and the NULL do not — a
    model that takes no effort parameter was observed to have none, which is a
    fact rather than the silence UNKNOWN_EFFORT stands for.
    """
    return row.effort is not None and row.effort != UNKNOWN_EFFORT


def names_an_agent(row):
    return named_or_none(row.agent_name, UNKNOWN_AGENT_NAME) is not None


def names_a_session(row):
    return named_or_none(row.session_name, UNKNOWN_SESSION_NAME) is not None


def named_or_none(name, marker):
    """The name, or None for the two ways a row can carry none of one.

    A NULL and the marker are the two halves of the distinction in
    notes/unknownLogValues.md — nobody spoke, and somebody should have. They are
    one thing to a fold picking the best row. Collapsing them is this
    function's job and not every caller's: `session_name` takes the collapsed
    answer, because a session prints one name or none, while `names_by_agent`
    keeps what the row stored so the two absences stay distinguishable.
    """
    return None if name is None or name == marker else name
