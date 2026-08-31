"""One tick of the panel: which sessions to draw, and what each one holds.

The half of session_panel.py that talks to the database. Taking a pane,
deciding when to repaint and giving the pane back are not here, and nothing
here writes to a terminal — a caller wanting a tick's numbers without a screen
calls poll_all and formats them itself.

poll gathers eight lists and session_tree.build reads seven of
them. As a bare tuple every one of those was a position, and the seven the tree
takes all carry rows whose first field is `agent_id` — so two swapped at a call
site built a tree out of the wrong rows and raised nothing at all. Naming them
is what turns a transposition into an AttributeError, and it is why the two
read-shaped lists are not both called `reads`.

A namedtuple rather than a class, because the panel decides whether to repaint
by comparing this tick's polls against the last one's. That comparison is tuple
equality over the whole poll, and it has to stay exact and free.
"""

from collections import namedtuple
from datetime import datetime, timedelta

import file_read_store
import log_store
import time_utils
from claude_events import ClaudeEvent

# Seven lists agent_claims.settled folds for the tree, and `reads` — every read,
# one row each, which no frame has room for and only the click-through page lists.
# It rides on the same poll so that list and the counts above it come from one
# instant. Which store method fills each is in session_panel.poll, the only
# thing that builds one of these from a database.
#
# Everything but `read_totals` defaults to empty, so a caller holding only
# reads — an older test, a reader that does not care — still gets a tree, with
# nothing hung on it.
SessionPoll = namedtuple(
    "SessionPoll",
    "read_totals skills models efforts names contexts agents reads",
    defaults=((),) * 7)


# The title the skill rows carry in the `logs` table. Named here rather than in
# log_store, which owns that table and deliberately knows nothing about what
# any one title means.
_SKILL_TITLE = ClaudeEvent.SKILL_TRIGGERED.value


class ShownSessions:
    """Every session this panel has drawn, in the order it first drew them.

    The panel used to be a window over the tables and nothing more, so a
    session that thought for longer than the window blinked out and came back
    on its next read. Watching one vanish mid-thought is the moment that costs
    most, and it is the moment the panel is open for — so the window now
    admits a session and nothing ever evicts it. Held here rather than derived
    from the tables because "has this panel ever drawn you" is a fact about
    this run and no query can answer it.

    Kept for the life of one run, which is what "until the script stops" means:
    a new panel starts empty and the window seeds it again.
    """

    def __init__(self):
        self._shown = []

    def update(self, active):
        """The sessions to draw now, given the ones active this poll.

        Active first, then the quiet ones, each in the order it first appeared.
        Two orders would be one too many for a reader comparing figures down a
        column, so first-seen is kept inside each group; between the groups it
        gives way, because a frame taller than the pane is cut from the bottom
        and the sessions still running are the ones worth the room.

        A session moving between the groups reorders the frame under whoever is
        reading it, which is the cost this buys the stickiness with. It happens
        once a minute at most per session, rather than the once a second the
        sliding window would have cost.
        """
        for session_id in active:
            if session_id not in self._shown:
                self._shown.append(session_id)
        busy = set(active)
        return ([session_id for session_id in self._shown
                 if session_id in busy]
                + [session_id for session_id in self._shown
                   if session_id not in busy])


def sessions_to_draw(db_path, session_id, window_minutes, now=None,
                     shown=None):
    """Which sessions this poll covers, in drawing order.

    A named session is always drawn, busy or not: a panel pointed at one
    session must keep showing its totals when it goes quiet, which is exactly
    the question the footer's clock exists to answer. The window applies only
    when nothing was named.

    `shown` is the run's ShownSessions, and is what makes the window admit
    rather than filter. Without one this is the window alone, which is what a
    single call — a caller asking who is active right now, rather than a panel
    keeping a frame — actually wants.
    """
    if session_id is not None:
        return [session_id]
    active = recently_active(db_path, window_minutes, now)
    return active if shown is None else shown.update(active)


def recently_active(db_path, window_minutes, now=None):
    """The sessions that logged anything, or read a file, inside the window.

    Both tables, because the panel draws from both, and a read is not logged
    with an agent id of its own — `file_reads` is where a read is recorded, so
    a session whose only recent activity is reading is only visible there.

    The `logs` side counts any row naming both a session and an agent. It used
    to count only `Skill Triggered`, which meant a session that had started and
    was working showed nothing until it happened to read a file or reach for a
    skill.

    The two lists are concatenated, reads first, rather than interleaved. Their
    orders come from MIN(id) over two different tables, and an id from one says
    nothing about where it falls in the other — the same reason
    session_tree._order sorts a branch with no reads last instead of guessing
    a place for it among the others.
    """
    since = window_start(window_minutes, now)
    sessions = file_read_store.sessions_active_since(db_path, since)
    seen = set(sessions)
    for session_id in log_store.sessions_active_since(db_path, since):
        if session_id not in seen:
            seen.add(session_id)
            sessions.append(session_id)
    return sessions


def window_start(window_minutes, now=None):
    """The ISO timestamp the window opens at, in the form the tables store.

    Built with time_utils.current_iso rather than isoformat directly, so the
    cutoff is written by the same rule that wrote every row it is compared
    against. The comparison is a text one in SQL, which only holds because both
    sides come from there.
    """
    moment = datetime.now() if now is None else now
    return time_utils.current_iso(moment - timedelta(minutes=window_minutes))


def poll(db_path, session_id):
    """This session's reads, skills, models, efforts, names and contexts.

    Seven folded queries against the same database rather than one join. The two tables
    answer different questions and an agent can be in either without being in
    the other, so a join would have to be an outer one in both directions —
    which SQLite cannot write directly — and would multiply a five-read agent's
    rows by its three skills before anything was summed. Folding them together
    is session_tree.build's job, on agent_id. See the decision note
    notes/features/telemetry/adrs/Two tables, folded in Python rather than
    joined in SQL.md.

    `models` is the model each agent ran, off the same `logs` table under the
    same index, and it is what makes each line's token figure that agent's own
    rather than the same reads costed twice —
    notes/features/telemetry/adrs/costedByModelRan.md.

    `efforts` is what each agent ran at, off that same table and index again —
    the other half of the pair [[modelEffortColumns]] put on every row. Its own
    query rather than a widening of `models`, because an agent whose effort was
    observed later than its model would otherwise arrive as two rows for one
    model and be settled on the wrong question — log_store.py's
    _SELECT_EFFORTS_BY_AGENT has it in full.

    `names` is what each agent and the session itself are called, off that
    same table and index again — the two columns
    notes/features/logger/adrs/sessionAgentNameColumns.md added. A
    query of its own rather than a widening of `models`, because its rows are
    grouped by a different pair and a group by both would multiply an agent
    that was renamed by the models it ran.

    `contexts` is how full each agent's context was when it was last measured —
    the one figure on the frame that is recorded rather than estimated, off the
    `context_tokens` column the hook writes from the transcript it is handed.
    A query of its own again, and the only one that arrives already folded to
    one row per agent, because a context size is a measurement and not a claim
    — notes/features/telemetry/adrs/Context is measured, the reads are
    estimated.md.

    `agents` is which agents exist at all and what each claimed as its parent.
    The other five say what an agent is; this one says where it hangs, and it
    is the only source that can say so before the agent has read anything —
    `file_reads` has no row for an agent that has read nothing, and until this
    query existed such an agent was not on the tree.

    `reads` is the odd one out: every read, one row each, unfolded. The
    frame never draws it — a panel line has room for a count and not for a
    hundred paths — and the click-through page is what lists it. It rides on
    the same poll rather than being queried when the page is written, so the
    list and the counts beside it come from the same instant: a page that
    queried for itself could list a read the count above it had not caught up
    to. It is also what keeps session_page.render a function of its arguments
    and nothing else.

    Returned as one SessionPoll so the caller has one value to compare against
    the last tick: a frame is redrawn when any of the eight moved, and a poll
    that returned them separately would have made that eight comparisons that
    could get out of step.
    """
    return SessionPoll(
        read_totals=file_read_store.totals_by_agent(db_path, session_id),
        skills=log_store.messages_by_agent(db_path, session_id, _SKILL_TITLE),
        models=log_store.models_by_agent(db_path, session_id),
        efforts=log_store.efforts_by_agent(db_path, session_id),
        names=log_store.names_by_agent(db_path, session_id),
        contexts=log_store.context_by_agent(db_path, session_id),
        agents=log_store.agents_by_session(db_path, session_id),
        reads=file_read_store.reads_by_agent(db_path, session_id))


def poll_all(db_path, session_ids):
    """One tick's data for every session on the frame, in drawing order.

    A tuple of (session id, SessionPoll) pairs, so the caller has one value to
    compare against the last tick — the same reason a poll is one record rather
    than seven returns. The ids are part of that value on purpose: a
    session entering or leaving the window changes the frame even when every
    remaining session's rows are identical.
    """
    return tuple((session_id, poll(db_path, session_id))
                 for session_id in session_ids)
