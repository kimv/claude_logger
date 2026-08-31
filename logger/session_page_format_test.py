"""Characterization tests for session_page_format: the page, as one string.

Naming: G_<premise>_W_<action>_T_<assert>.

Written as a net under the wave C moves, and the net is a golden file: the whole
rendered document is compared against `session_page_expected.html` beside this
file, byte for byte. Not an assertion per column, because a refactor that moves
those columns is exactly the change an assertion per column would let through.

When the golden test fails, diff the two — pytest prints the first differing
line. A deliberate change to the page means regenerating the golden with
`write_expected_page()` below and reading the diff before committing it. An
accidental one means the refactor changed the page, which is the whole reason
the file is here.

The rest are about the summary table's link into the reads table, which is the
failure the anchors module exists to prevent: a file count links down to the
block of reads it counted, so a count linking to an anchor nobody wrote is a
click that goes nowhere and raises nothing.
"""

import os
import re

import file_read_store
import log_store
import session_page_format
import session_poll
import session_tree
from log_values import (MAIN_AGENT_ID, PARENT_CLAIM_NOT_FOUND,
                        UNKNOWN_EFFORT)

TEST_LOGS_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "test_logs")

EXPECTED_PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "session_page_expected.html")

SESSION_ID = "aaaa1111-bbbb-2222-cccc-333333333333"
SKILL_TITLE = "Skill Triggered"

# Fixed and in the past, so the golden page never moves. Only the clock part of
# a read_at reaches the page, but the whole string is what the columns store.
DAY = "2026-08-30T"


def create_test_db(name):
    """A fresh database path of this test's own, with nothing in it."""
    os.makedirs(TEST_LOGS_ROOT, exist_ok=True)
    db_path = os.path.join(TEST_LOGS_ROOT, "{}.db".format(name))
    for suffix in ("", "-wal", "-shm"):
        if os.path.exists(db_path + suffix):
            os.remove(db_path + suffix)
    return db_path


def read(db_path, agent_id, clock, file_path="notes/codeStandards.md",
         parent=None, tool="Read", window=None, sonnet=1200, opus=1560,
         estimate_of=None):
    file_read_store.append(db_path, file_read_store.Read(
        read_at=DAY + clock, session_id=SESSION_ID, agent_id=agent_id,
        parent_agent_id=parent, tool_name=tool, file_path=file_path,
        sonnet_tokens=sonnet, opus_tokens=opus, read_range=window,
        estimate_of=estimate_of))


def logged(db_path, agent_id, clock, title="Session Start", message="started",
           **fields):
    log_store.append(db_path, log_store.LogRow(
        logged_at=DAY + clock, tag="INFO", message=message,
        session_id=SESSION_ID, agent_id=agent_id, title=title, **fields))


def populated_db(name):
    """Over fifteen lines because it is one declarative list of rows: every
    shape the page has a rendering for, and splitting it would hide the
    fixture the golden page is generated from.

    The main thread and two placed subagents, one nested under the other; an
    agent whose parent is a marker, which hangs under the session with a note;
    an agent seen only in `logs`, which has no figures at all; a read with a
    window, two costed from their output because they named no file, and one
    nothing could measure; skills, models, names and a context.

    Every shape the effort column has a rendering for is here too, because the
    two absences print differently and only a fixture carrying both proves it:
    a level, `none` for a model that takes no effort parameter, the marker for
    an agent nothing observed, and a NULL for a row from before the column.
    """
    db_path = create_test_db(name)
    read(db_path, MAIN_AGENT_ID, "14:01:07")
    read(db_path, MAIN_AGENT_ID, "14:01:29", file_path="logger/session_page.py",
         window="lines 1-120")
    read(db_path, MAIN_AGENT_ID, "14:01:45", file_path=None, tool="Bash",
         sonnet=310, opus=419, estimate_of=file_read_store.OUTPUT_ESTIMATE)
    read(db_path, "sub00001", "14:02:11", file_path="logger/session_tree.py",
         parent=MAIN_AGENT_ID, sonnet=8100, opus=10530)
    read(db_path, "sub00001", "14:02:40", file_path=None, tool="Glob",
         parent=MAIN_AGENT_ID, sonnet=110, opus=143,
         estimate_of=file_read_store.OUTPUT_ESTIMATE)
    read(db_path, "grand001", "14:03:02", file_path="notes/projectOverview.md",
         parent="sub00001", tool="Grep", window="matching lines only",
         sonnet=430, opus=559)
    read(db_path, "orphan01", "14:04:15", file_path="README.md",
         parent=PARENT_CLAIM_NOT_FOUND, sonnet=90, opus=117)
    read(db_path, "orphan01", "14:04:31", file_path="/usr/bin/claude",
         parent=PARENT_CLAIM_NOT_FOUND, tool="Bash", sonnet=None, opus=None)
    logged(db_path, MAIN_AGENT_ID, "14:00:59", model="claude-opus-5",
           effort="xhigh", session_name="wave C, the net",
           context_tokens=48210)
    logged(db_path, MAIN_AGENT_ID, "14:01:04", title=SKILL_TITLE,
           message="notes")
    logged(db_path, MAIN_AGENT_ID, "14:01:05", title=SKILL_TITLE,
           message="todo")
    logged(db_path, "sub00001", "14:02:09", model="claude-sonnet-5",
           effort="low", agent_name="Explore", parent_agent_id=MAIN_AGENT_ID,
           context_tokens=12800)
    logged(db_path, "grand001", "14:03:00", model="claude-sonnet-5",
           effort=UNKNOWN_EFFORT, parent_agent_id="sub00001")
    logged(db_path, "skillonly", "14:05:00", title=SKILL_TITLE,
           message="worktree", parent_agent_id=MAIN_AGENT_ID,
           model="claude-haiku-4-5-20251001", effort="none")
    return db_path


def rendered(db_path):
    """The page for that database, as the panel would write it."""
    poll = session_poll.poll(db_path, SESSION_ID)
    return session_page_format.render(session_tree.build(SESSION_ID, poll),
                                      poll.reads)


def write_expected_page():
    """Regenerate the golden page. Called by hand, never by the suite."""
    with open(EXPECTED_PAGE, "w", encoding="utf-8") as page:
        page.write(rendered(populated_db("page_golden")))


def G_a_session_with_every_kind_of_agent_W_its_page_is_rendered_T_it_matches_the_golden_page_byte_for_byte():
    # given
    db_path = populated_db("page_golden")

    # when
    page = rendered(db_path)

    # then
    with open(EXPECTED_PAGE, encoding="utf-8") as expected:
        assert page == expected.read()


def G_a_session_with_reads_W_its_page_is_rendered_T_every_file_count_links_to_a_heading_that_exists():
    # given - the trap the anchors are for: a count is a link down to the reads
    # it counted, and the reads table is what writes the heading it lands on
    db_path = populated_db("page_anchors")

    # when
    page = rendered(db_path)

    # then
    linked = set(re.findall(r'href="#(reads[^"]*)"', page))
    written = set(re.findall(r'id="(reads[^"]*)"', page))
    assert linked
    assert linked <= written


def G_an_agent_that_read_nothing_W_its_page_is_rendered_T_its_count_is_not_a_link():
    # given - a link to a heading nobody wrote is the failure mode, so an
    # agent with no block gets a plain number
    db_path = populated_db("page_no_link")

    # when
    page = rendered(db_path)

    # then
    assert 'href="#reads-skillonly"' not in page
    assert 'id="reads-skillonly"' not in page


def G_an_agent_whose_parent_is_a_marker_W_its_page_is_rendered_T_the_row_says_the_parent_is_unresolved():
    # given
    db_path = populated_db("page_unresolved")

    # when
    page = rendered(db_path)

    # then
    assert "parent unresolved" in page
    assert PARENT_CLAIM_NOT_FOUND not in page


def G_a_tree_with_no_reads_passed_W_the_page_is_rendered_T_the_reads_table_says_none_were_passed():
    # given - a caller holding only a tree still gets a page
    db_path = populated_db("page_tree_only")
    tree = session_tree.build(SESSION_ID, session_poll.poll(db_path,
                                                            SESSION_ID))

    # when
    page = session_page_format.render(tree)

    # then
    assert "No individual reads were passed to this page." in page
    assert 'href="#reads' not in page


def G_a_session_name_holding_markup_W_the_page_is_rendered_T_it_is_escaped_once():
    # given - the constructor is the one place a cell is escaped, so a name
    # that looks like a tag has to survive as text
    db_path = create_test_db("page_escaping")
    read(db_path, MAIN_AGENT_ID, "14:01:07")
    logged(db_path, MAIN_AGENT_ID, "14:00:59",
           session_name="<script>alert(1)</script>")

    # when
    page = rendered(db_path)

    # then
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    assert "<script>" not in page


def G_agents_at_four_kinds_of_effort_W_the_page_is_rendered_T_each_prints_as_what_the_row_stored():
    # given - the trade the page is the other end of: the panel writes the
    # model word alone for both absences, and this column has room to say which
    db_path = populated_db("page_efforts")

    # when
    page = rendered(db_path)

    # then
    assert "<td><code>xhigh</code></td>" in page
    assert "<td><code>none</code></td>" in page
    assert "<td><code>{}</code></td>".format(UNKNOWN_EFFORT) in page


def G_an_agent_both_synthetic_and_unresolved_W_its_page_is_rendered_T_both_notes_are_on_the_row():
    # given - an agent that has logged and not yet read, whose parent is a
    # marker, is both facts at once, and the panel draws a red `?` it leaves
    # this page to explain
    db_path = create_test_db("page_two_notes")
    read(db_path, MAIN_AGENT_ID, "14:01:07")
    logged(db_path, MAIN_AGENT_ID, "14:00:59", model="claude-opus-5")
    logged(db_path, "lost0001", "14:05:00", model="claude-sonnet-5",
           parent_agent_id=PARENT_CLAIM_NOT_FOUND)

    # when
    page = rendered(db_path)

    # then
    assert "read no files" in page
    assert "parent unresolved" in page
