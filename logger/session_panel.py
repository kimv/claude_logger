"""A live panel of what a session has read, redrawn in place.

    python3 logger/session_panel.py                    # every recent session
    python3 logger/session_panel.py <session id>       # just that one
    python3 logger/session_panel.py --window 60
    python3 logger/session_panel.py <session id> --hyperlink never
    python3 logger/session_panel.py <session id> --env test

`file_read_tail.py` prints one line per read, as it lands. That is the right
shape for `cut` and for a spreadsheet, and the wrong shape for the question
asked while a session is still running: how much has it spent so far, which
agent spent it, and what each of them loaded. A running total belongs on a line
that gets rewritten, not on one that scrolls away — so this is the other reader
over the same table. It polls once a second, folds the session's reads into the
tree of agents that made them, and repaints one frame. Nothing scrolls, and
nothing accumulates.

Each poll reads two tables, not one: `file_reads` for what each agent read, and
`logs` for the skills each reached for, what each ran as and is called, how
full its context was, and which agents exist at all. They are folded together
on agent_id in session_tree.py rather than joined in SQL — see poll below, and
the decision note it names.

The session id is optional, as it is in `file_read_tail.py`. Naming one draws
that session and nothing else, for as long as the panel runs, whether or not it
stays busy. Naming none draws every session that has logged anything in the
last minute — one tree each, stacked, under a single footer, rather than one
tree of all of them, which would not be a tree: they have no common root and
inventing one would claim a relationship that does not exist.

Any row counts as activity, so long as it names both a session and an agent.
Waiting for a file read or a skill meant a session that had started and was
working showed nothing at all, and the same widening one level down puts an
agent on the tree on its first log row rather than on its first read.

The window selects *sessions*, and each selected session is then drawn whole.
Drawing only the agents that were themselves busy in the window would cut
branches out of the middle of a tree — a quiet parent whose subagent is still
reading — and leave a shape that no longer says who spawned whom.

The window admits sessions and never removes them. It decides what is on the
frame when the panel starts, and it lets a session that starts later join —
but a session already drawn stays drawn until the panel stops, because a
session that blinks out while it is thinking is the one moment the reader most
wants it. The ones still active hold the top of the frame and the quiet ones
sit below them.

The old tailer is untouched and still works exactly as it did.

## The pane

The panel takes the alternate screen — the same screen `less` and `vim` use —
and gives it back on exit. That is what makes a resize correct: there is no
scrollback to reflow, so a new size is just a repaint, where a panel that
repainted by walking the cursor up N lines would smear the moment N stopped
matching the reflowed frame above it. It also means an hour of redraws leaves
nothing behind in the pane's own history. The one thing the alternate screen
costs is that the panel vanishes when it ends, so the last frame is printed
once more on the way out, plainly, on the normal screen.

Each frame is one string and one write. The order inside it matters: draw over
what is there, then erase whatever the new frame did not cover. Erasing first
and drawing after is what produces the flicker people blame on the redraw — the
pane is genuinely empty for the moment between the two.

## Clicking an id

Every id on the frame is boxed to four characters, so the columns line up. Four
characters cannot be pasted into anything, so each one is an OSC 8 hyperlink to
a page this writes beside the database, listing every agent's full id — see
session_page.py.

In Terminator a link needs **Ctrl+left-click** unless *Preferences → Global →
"Open links with a single click"* is on; there is no right-click "Open link"
for these, because Terminator's popup menu only consults its regex matcher.
There is no way to ask a terminal whether it supports OSC 8 at all, so
`--hyperlink` follows what `ls --hyperlink` does: `auto` (the default) means
whenever stdout is a terminal, and `never` turns both the escapes and the page
off. The page path is printed by `--help`, so it can always be opened by hand.

## Watching it beside the log

The panel is meant for a pane of its own next to `log_tail.py`. In Terminator,
Split Horizontally builds a `VPaned`, so a saved layout for the two is:

    [profiles]
      [[monitor]]
        scrollback_lines = 200
        disable_mousewheel_zoom = True
        exit_action = hold
        use_custom_command = False
    [layouts]
      [[agents]]
        [[[window0]]]
          type = Window
          parent = ""
        [[[child1]]]
          type = VPaned
          parent = window0
          order = 0
          ratio = 0.5
        [[[terminal1]]]
          type = Terminal
          parent = child1
          order = 0
          profile = monitor
          command = python3 logger/session_panel.py <session id>
        [[[terminal2]]]
          type = Terminal
          parent = child1
          order = 1
          profile = monitor

launched with `terminator -l agents`. Three of those profile keys earn their
place: `exit_action = hold` keeps the pane open when the command dies, since a
layout command replaces the shell and would otherwise take the traceback with
it; `scrollback_lines` is small because a redrawing panel has no history worth
keeping; and `disable_mousewheel_zoom` stops a stray Ctrl+wheel changing the
cell grid mid-redraw. Never set `use_custom_command = True` in a profile a
layout uses — the profile's command wins over the layout's, and both panes
silently run the same thing. Ctrl+Shift+X zooms a pane; Ctrl+Shift+Z scales the
font instead, which reflows the frame.

To split a window that is already open, `remotinator hsplit -x python3
logger/session_panel.py <session id>` runs it in the new pane — though not in a
window launched from a saved layout, which is not on the DBus session.
"""

import argparse
import os
import shutil
import signal
import sys
import time
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import file_read_store  # noqa: E402
import log_store  # noqa: E402
import session_page  # noqa: E402
import session_panel_format  # noqa: E402
import session_tree  # noqa: E402
import time_utils  # noqa: E402
from claude_events import ClaudeEvent  # noqa: E402
from logs_config import LogsConfig  # noqa: E402

# The title the skill rows carry in the `logs` table. Named here rather than in
# log_store, which owns that table and deliberately knows nothing about what
# any one title means.
_SKILL_TITLE = ClaudeEvent.SKILL_TRIGGERED.value

_DEFAULT_INTERVAL_SECONDS = 1.0

# How recently a session must have logged something to join the frame when no
# session is named. One minute because the panel answers "what is running now",
# and a tight window answers it more literally: a session that has said nothing
# for a minute was not started by whoever just opened this panel.
#
# It gates joining and never leaving — see ShownSessions. So this decides what
# the panel opens with, and after that it only ever lets more in. `--window`
# widens what a fresh panel starts with, which is the one thing a person still
# wants a knob for.
_DEFAULT_WINDOW_MINUTES = 1.0

_DEFAULT_ENV = "dev"
_ENV_CHOICES = (_DEFAULT_ENV, "test")

# Where the unit test suites under logger/ point their own databases; --env
# test lets a person watch those same rows live instead of setting
# CLAUDE_HARNESS_LOGS_ROOT by hand. The same option file_read_tail.py carries.
_TEST_LOGS_ROOT = "./test_logs"

_HYPERLINK_CHOICES = ("auto", "always", "never")
_DEFAULT_HYPERLINK = "auto"

# Entering the alternate screen clears it, so nothing sends an erase-display
# after it — and nothing ever sends CSI 3J, which erases the scrollback that
# belongs to whoever was using the pane first.
_ENTER_ALT_SCREEN = "\033[?1049h"
_LEAVE_ALT_SCREEN = "\033[?1049l"
_HIDE_CURSOR = "\033[?25l"
_SHOW_CURSOR = "\033[?25h"
_HOME = "\033[H"
_ERASE_LINE = "\033[K"
_ERASE_BELOW = "\033[J"

# Synchronized output: hold the frame until it is complete, then show it all at
# once. VTE knows this mode and keeps it permanently reset, so under Terminator
# it costs sixteen bytes a frame and does nothing — the single write and the
# draw-then-erase order are what actually keep the panel from tearing there.
# It is sent anyway because it works the moment the same script is run under a
# terminal that implements it, and because a terminal that has never heard of
# it ignores an unknown private mode.
_BEGIN_SYNC = "\033[?2026h"
_END_SYNC = "\033[?2026l"

_FALLBACK_SIZE = (80, 24)

_NOTHING_YET = (
    "No file reads or skills recorded for session {}.\n"
    "Either no session by that id has read anything or reached for a skill "
    "yet, or the database predates the parent agent id column and no session "
    "has written to it since — one read from any live session migrates it.")

# What the no-session panel says instead of a frame, both while it is running
# and on the way out. It states the window because the window is the whole
# reason the frame is empty, and a panel that just showed nothing would read
# like one that had lost the database.
_NOTHING_ACTIVE = "No session has logged anything in the last {}."
_WATCHING = "Watching for one that does."


def resolve_db_path(env):
    """The database --env selects, absent an explicit --db override."""
    if env == "test":
        return LogsConfig(root_path_override=_TEST_LOGS_ROOT).db_path
    return LogsConfig().db_path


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
    """This session's reads, skills, models, names and contexts. One tick.

    Six folded queries against the same database rather than one join. The two tables
    answer different questions and an agent can be in either without being in
    the other, so a join would have to be an outer one in both directions —
    which SQLite cannot write directly — and would multiply a five-read agent's
    rows by its three skills before anything was summed. Folding them together
    is session_tree.build's job, on agent_id. See the decision note
    notes/features/telemetry/adrs/Two tables, folded in Python rather than
    joined in SQL.md.

    The third is the model each agent ran, off the same `logs` table under the
    same index, and it is what makes each line's token figure that agent's own
    rather than the same reads costed twice —
    notes/features/telemetry/adrs/costedByModelRan.md.

    The fourth is what each agent and the session itself are called, off that
    same table and index again — the two columns
    notes/features/logger/adrs/sessionAgentNameColumns.md added. A
    query of its own rather than a widening of the third, because its rows are
    grouped by a different pair and a group by both would multiply an agent
    that was renamed by the models it ran.

    The fifth is how full each agent's context was when it was last measured —
    the one figure on the frame that is recorded rather than estimated, off the
    `context_tokens` column the hook writes from the transcript it is handed.
    A query of its own again, and the only one that arrives already folded to
    one row per agent, because a context size is a measurement and not a claim
    — notes/features/telemetry/adrs/Context is measured, the reads are
    estimated.md.

    The sixth is which agents exist at all and what each claimed as its parent.
    The other five say what an agent is; this one says where it hangs, and it
    is the only source that can say so before the agent has read anything —
    `file_reads` has no row for an agent that has read nothing, and until this
    query existed such an agent was not on the tree.

    The seventh is the odd one out: every read, one row each, unfolded. The
    frame never draws it — a panel line has room for a count and not for a
    hundred paths — and the click-through page is what lists it. It rides on
    the same poll rather than being queried when the page is written, so the
    list and the counts beside it come from the same instant: a page that
    queried for itself could list a read the count above it had not caught up
    to. It is also what keeps session_page.render a function of its arguments
    and nothing else.

    Returned as one tuple so the caller has one value to compare against the
    last tick: a frame is redrawn when any of the seven moved, and a poll that
    returned them separately would have made that seven comparisons that could
    get out of step.
    """
    return (file_read_store.totals_by_agent(db_path, session_id),
            log_store.messages_by_agent(db_path, session_id, _SKILL_TITLE),
            log_store.models_by_agent(db_path, session_id),
            log_store.names_by_agent(db_path, session_id),
            log_store.context_by_agent(db_path, session_id),
            log_store.agents_by_session(db_path, session_id),
            file_read_store.reads_by_agent(db_path, session_id))


def poll_all(db_path, session_ids):
    """One tick's data for every session on the frame, in drawing order.

    A tuple of (session id, poll) pairs, so the caller has one value to compare
    against the last tick — the same reason poll returns its two lists as one
    tuple rather than separately. The ids are part of that value on purpose: a
    session entering or leaving the window changes the frame even when every
    remaining session's rows are identical.
    """
    return tuple((session_id, poll(db_path, session_id))
                 for session_id in session_ids)


def render(polls, size, window_minutes=_DEFAULT_WINDOW_MINUTES, pages=None,
           unicode_safe=True, decorated=True):
    """One frame's lines, from one tick's polls.

    No sessions at all is only reachable with none named, and prints why the
    frame is empty rather than an empty frame. The window is named in that
    line, so `pages` and the tree building below are skipped entirely.
    """
    if not polls:
        return _idle_lines(window_minutes, size)
    trees = [(_tree(rows, session_id), _url_of(pages, session_id))
             for session_id, rows in polls]
    return session_panel_format.frames(
        trees, size[0], size[1], unicode_safe=unicode_safe,
        decorated=decorated)


def _idle_lines(window_minutes, size):
    """The two lines a no-session panel shows while every session is quiet."""
    return [line[:size[0]] for line in
            (_NOTHING_ACTIVE.format(_minutes(window_minutes)), _WATCHING)]


def _minutes(window_minutes):
    """The window as it reads in a sentence: minute, 15 minutes, 2.5 minutes.

    The number prints as 15 rather than 15.0, and 2.5 is left alone. One is
    the default and so the common case, and "in the last 1 minutes" is not a
    sentence — it drops the digit rather than pluralising around it.
    """
    if window_minutes == 1:
        return "minute"
    return "{:g} minutes".format(window_minutes)


def _tree(rows, session_id):
    """One poll's folded lists, as the tree everything downstream draws from.

    The seventh list is not among them. The tree arranges agents, and a list of
    individual reads is not an arrangement — it is detail hung off the agents
    once they are placed, which is the page's business and not the tree's.
    """
    reads, skills, models, names, contexts, agents = rows[:6]
    return session_tree.build(session_id, reads, skills, models, names,
                              contexts, agents)


def _reads(rows):
    """One poll's individual reads, or none from a poll taken before they were."""
    return rows[6] if len(rows) > 6 else ()


def paint_frame(lines):
    """The bytes of one frame: home, draw each line over what was there, erase.

    Every line ends with an erase-to-end-of-line rather than being padded out
    with spaces, so a line that shortened does not leave the tail of the last
    one behind it, and a single erase-below at the end clears whatever rows the
    frame no longer reaches. Assembled into one string because a frame written
    in pieces can be repainted by the terminal halfway through.
    """
    body = "".join(line + _ERASE_LINE + "\r\n" for line in lines[:-1])
    last = lines[-1] + _ERASE_LINE if lines else ""
    return (_BEGIN_SYNC + _HOME + body + last + _ERASE_BELOW + _END_SYNC)


def follow(db_path, session_id, links,
           window_minutes=_DEFAULT_WINDOW_MINUTES,
           interval=_DEFAULT_INTERVAL_SECONDS, out=None, shown=None):
    """Poll until interrupted, repainting whenever anything changed.

    A frame is only written when the rows or the pane's size differ from the
    last tick. The rows are namedtuples in a list, so comparing them is exact
    and free, and the pages beside the database are rewritten on the same
    condition for the same reason: each is derived entirely from these rows, so
    equal rows mean identical pages.

    Which sessions to poll is asked again every tick, not once here, so a
    session that starts after the panel did is drawn on the frame after it
    starts. With a session named that call is a constant and costs nothing.

    `shown` carries what has already been drawn across those ticks, and is the
    caller's rather than this loop's because the frame printed after the loop
    ends has to hold the same sessions the last live one did.
    """
    out = sys.stdout if out is None else out
    pages = _Pages(db_path) if links else None
    unicode_safe = _can_encode_box_drawing(out)
    last_polls = last_size = None
    while True:
        polls = poll_all(db_path, sessions_to_draw(db_path, session_id,
                                                   window_minutes,
                                                   shown=shown))
        size = _terminal_size()
        if (polls, size) != (last_polls, last_size):
            if pages is not None and polls != last_polls:
                pages.refresh(polls)
            lines = render(polls, size, window_minutes, pages, unicode_safe)
            out.write(paint_frame(lines))
            out.flush()
            last_polls, last_size = polls, size
        time.sleep(interval)


def follow_plainly(db_path, session_id,
                   window_minutes=_DEFAULT_WINDOW_MINUTES,
                   interval=_DEFAULT_INTERVAL_SECONDS, out=None, shown=None):
    """The same poll, printed as plain frames, for output that is not a screen.

    No escape sequences at all, a blank line between frames, and no page
    written — a run that was piped into `head` should leave nothing behind and
    should not have its numbers wrapped in anything that has to be stripped.
    """
    out = sys.stdout if out is None else out
    unicode_safe = _can_encode_box_drawing(out)
    last_polls = None
    while True:
        polls = poll_all(db_path, sessions_to_draw(db_path, session_id,
                                                   window_minutes,
                                                   shown=shown))
        if polls != last_polls:
            for line in render(polls, _terminal_size(), window_minutes,
                               unicode_safe=unicode_safe, decorated=False):
                print(line, file=out)
            print(file=out)
            out.flush()
            last_polls = polls
        time.sleep(interval)


class _PageWriter:
    """The click-through page, and the URLs into it.

    Held as an object rather than a closure because the panel has to be able to
    say two things to it — here are new rows, and what is the URL for this
    agent — and because the path it writes to is worth being able to print.
    """

    def __init__(self, path):
        self.path = path

    def refresh(self, rows, session_id):
        session_page.write(self.path, _tree(rows, session_id), _reads(rows))

    def url(self, agent_id):
        return session_page.url(self.path, agent_id)


class _Pages:
    """The click-through page for each session on the frame.

    One page per session, each written beside the database and named after its
    own session, so a frame holding three sessions writes the same three files
    three single-session panels would have — and session_page.py keeps knowing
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
        for session_id, rows in polls:
            self._writer(session_id).refresh(rows, session_id)

    def url_for(self, session_id):
        """The callable that turns this session's agent ids into URLs."""
        return self._writer(session_id).url

    def paths(self):
        """Every page written so far, for a caller that wants to name them."""
        return [writer.path for writer in self._writers.values()]

    def _writer(self, session_id):
        if session_id not in self._writers:
            self._writers[session_id] = _PageWriter(
                session_page.page_path(self.db_path, session_id))
        return self._writers[session_id]


def _url_of(pages, session_id):
    return None if pages is None else pages.url_for(session_id)


def _terminal_size():
    """The pane's size now, asked once a tick rather than watched for.

    No SIGWINCH handler: a handler can fire in the middle of the one write a
    frame is made of, and a size that is a second stale is inside what a person
    resizing a window notices — the same argument the poll interval already
    makes about new rows.

    The fallback is applied here as well as passed in, because
    shutil.get_terminal_size only uses its own for an ioctl that *failed*
    before Python 3.11 — one that succeeds and answers zero is passed straight
    through, and a terminal answering zero is not hypothetical: it is what a
    pseudo-terminal reports until something sets its size. A zero height makes
    every line fall outside the frame, so the panel would draw nothing at all
    and give no reason for it.
    """
    size = shutil.get_terminal_size(fallback=_FALLBACK_SIZE)
    columns = size.columns if size.columns > 0 else _FALLBACK_SIZE[0]
    lines = size.lines if size.lines > 0 else _FALLBACK_SIZE[1]
    return (columns, lines)


def _can_encode_box_drawing(out):
    """Whether this stream can write the tree connectors.

    Asked once, at the start. A UnicodeEncodeError raised inside the write
    would end the loop from the alternate screen — recoverable, since the
    teardown runs, but a panel that dies on a locale is worse than one drawn
    out of dashes.
    """
    try:
        "├─└│…·".encode(out.encoding or "utf-8")
        return True
    except Exception:
        return False


def _links_wanted(choice, out):
    """Whether to emit hyperlinks, and so whether to write the page at all.

    `auto` is a terminal, the same rule `ls --hyperlink=auto` uses. There is no
    way to ask a terminal whether it understands OSC 8 — the specification says
    so outright — so `always` exists for the cases the guess gets wrong.
    """
    if choice == "never":
        return False
    if choice == "always":
        return True
    return out.isatty()


def _on_terminate(signum, frame):
    """Turn SIGTERM into an exception, so the teardown below still runs.

    Without this the process dies where it stands, leaving the pane on the
    alternate screen with an invisible cursor. SIGKILL cannot be helped;
    `reset` is the answer to that one.
    """
    raise SystemExit(0)


def run(db_path, session_id, links, window_minutes, interval, out=None):
    """Take the pane, poll until interrupted, and give the pane back.

    The teardown is in a finally rather than after the loop, because every way
    this ends — Ctrl+C, SIGTERM, an unexpected exception — has to leave the
    cursor visible and the pane restored. The last frame is printed again
    afterwards, on the normal screen: the alternate screen takes the panel with
    it when it goes, and the numbers it was showing are the reason anyone was
    watching.

    The run's ShownSessions is made here rather than inside the loop, because
    the frame printed on the way out has to hold what the last live frame held.
    Resolved from the window alone it would drop every session that had gone
    quiet, which is exactly the disappearance this is here to stop — and it
    would do it on the one frame that stays on the pane afterwards.
    """
    out = sys.stdout if out is None else out
    shown = ShownSessions()
    out.write(_ENTER_ALT_SCREEN + _HIDE_CURSOR)
    out.flush()
    try:
        follow(db_path, session_id, links, window_minutes, interval, out,
               shown)
    except KeyboardInterrupt:
        pass
    finally:
        out.write(_SHOW_CURSOR + _LEAVE_ALT_SCREEN)
        out.flush()
        _print_last_frame(db_path, session_id, window_minutes, out, shown)


def _print_last_frame(db_path, session_id, window_minutes, out, shown=None):
    """One plain frame on the way out, so the pane keeps the final numbers."""
    try:
        polls = poll_all(db_path, sessions_to_draw(db_path, session_id,
                                                   window_minutes,
                                                   shown=shown))
        if not any(any(rows) for _, rows in polls):
            print(_nothing_drawn(session_id, window_minutes), file=out)
            return
        for line in render(polls, _terminal_size(), window_minutes,
                           unicode_safe=_can_encode_box_drawing(out),
                           decorated=out.isatty()):
            print(line, file=out)
    except Exception:
        return


def _nothing_drawn(session_id, window_minutes):
    """Why there is no frame: the named session is empty, or none was active.

    Two different facts and two different sentences. A session named on the
    command line that has no rows is very likely a mistyped id or a database
    from before the parent column, which is what the longer message explains;
    no session being active is just a quiet minute.
    """
    if session_id is None:
        return _NOTHING_ACTIVE.format(_minutes(window_minutes))
    return _NOTHING_YET.format(session_id)


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(
        description="Watch what a session has read, as a live panel. With no "
                    "session named, every one that has logged something in "
                    "the last --window minutes is drawn, a tree each, and "
                    "stays drawn until the panel stops.")
    parser.add_argument(
        "session_id", nargs="?", default=None,
        help="the Claude Code session to draw; with none named, every session "
             "that logged in the last --window minutes is drawn, one tree "
             "each, because a single tree of all of them would not be a tree")
    parser.add_argument(
        "--hyperlink", choices=_HYPERLINK_CHOICES, default=_DEFAULT_HYPERLINK,
        help="make each truncated id a clickable link to a page listing the "
             "full ids, written beside the database as session-<id>.html; "
             "auto means whenever stdout is a terminal (default: %(default)s)")
    parser.add_argument(
        "--db", default=None,
        help="database to watch (default: resolved from --env)")
    parser.add_argument(
        "--env", choices=_ENV_CHOICES, default=_DEFAULT_ENV,
        help="which database --db defaults to: dev is the one in "
             "logs.config, test is the one the unit tests under logger/ "
             "write to (default: %(default)s)")
    parser.add_argument(
        "--interval", type=float, default=_DEFAULT_INTERVAL_SECONDS,
        help="seconds between polls (default: %(default)s)")
    parser.add_argument(
        "--window", type=float, default=_DEFAULT_WINDOW_MINUTES,
        metavar="MINUTES",
        help="how recently a session must have logged something to join the "
             "frame when no session is named; one already drawn stays drawn "
             "until the panel stops, and this is ignored when a session is "
             "named (default: %(default)s)")
    arguments = parser.parse_args(argv)
    if arguments.window <= 0:
        parser.error("--window must be greater than zero; a window of nothing "
                     "would draw nothing, whatever is running")
    return arguments


def main(argv=None):
    arguments = parse_arguments(argv)
    db_path = arguments.db or resolve_db_path(arguments.env)
    signal.signal(signal.SIGTERM, _on_terminate)
    if not sys.stdout.isatty():
        _run_plainly(db_path, arguments)
        return
    run(db_path, arguments.session_id,
        _links_wanted(arguments.hyperlink, sys.stdout), arguments.window,
        arguments.interval)


def _run_plainly(db_path, arguments):
    """The not-a-terminal path: no pane to take, so nothing to give back."""
    try:
        follow_plainly(db_path, arguments.session_id, arguments.window,
                       arguments.interval, shown=ShownSessions())
    except KeyboardInterrupt:
        pass
    except BrokenPipeError:
        # `| head` closes the pipe. Redirecting stdout at the fd level is what
        # stops the interpreter complaining about it again during shutdown.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


if __name__ == "__main__":
    main()
