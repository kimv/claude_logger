"""Characterization tests for session_page: the page a clicked id opens.

Naming: G_<premise>_W_<action>_T_<assert>.

Written before the wave C moves as a net under them. The page has no test of
its own today and three later steps cut into it, so what is pinned here is the
whole rendered document, byte for byte, against `session_page_expected.html`
beside this file. A golden file rather than an assertion per column: the page is
one string built from thirty small pieces, and a refactor that moves those
pieces is exactly the change an assertion per column would let through.

When that test fails, diff the two — `python3 -m pytest -k rendered_page` prints
the first differing line. A deliberate change to the page means regenerating the
golden with `write_expected_page()` below and reading the diff before committing
it. An accidental one means the refactor changed the page, which is the whole
reason the file is here.

The rest are about the summary table's link into the reads table, which is the
failure this page's split has to avoid: the file count on an agent's row links
to a heading the reads table writes, so a count linking to an anchor nobody
wrote is a click that goes nowhere and raises nothing.
"""

import os
import re

import file_read_store
import log_store
import session_page
import session_poll
import session_tree
from log_values import MAIN_AGENT_ID, PARENT_CLAIM_NOT_FOUND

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
         parent=None, tool="Read", window=None, sonnet=1200, opus=1560):
    file_read_store.append(db_path, read_at=DAY + clock,
                           session_id=SESSION_ID, agent_id=agent_id,
                           parent_agent_id=parent, tool_name=tool,
                           file_path=file_path, sonnet_tokens=sonnet,
                           opus_tokens=opus, read_range=window)


def logged(db_path, agent_id, clock, title="Session Start", message="started",
           **fields):
    log_store.append(db_path, logged_at=DAY + clock, tag="INFO",
                     message=message, session_id=SESSION_ID,
                     agent_id=agent_id, title=title, **fields)


def populated_db(name):
    """One session with every shape the page has a rendering for.

    The main thread and two placed subagents, one nested under the other; an
    agent whose parent is a marker, which hangs under the session with a note;
    an agent seen only in `logs`, which has no figures at all; a read with a
    window and a read that named no file; skills, models, names and a context.
    """
    db_path = create_test_db(name)
    read(db_path, MAIN_AGENT_ID, "14:01:07")
    read(db_path, MAIN_AGENT_ID, "14:01:29", file_path="logger/session_page.py",
         window="lines 1-120")
    read(db_path, "sub00001", "14:02:11", file_path="logger/session_tree.py",
         parent=MAIN_AGENT_ID, sonnet=8100, opus=10530)
    read(db_path, "sub00001", "14:02:40", file_path=None, tool="Glob",
         parent=MAIN_AGENT_ID, sonnet=None, opus=None)
    read(db_path, "grand001", "14:03:02", file_path="notes/projectOverview.md",
         parent="sub00001", tool="Grep", window="matching lines only",
         sonnet=430, opus=559)
    read(db_path, "orphan01", "14:04:15", file_path="README.md",
         parent=PARENT_CLAIM_NOT_FOUND, sonnet=90, opus=117)
    logged(db_path, MAIN_AGENT_ID, "14:00:59", model="claude-opus-5",
           session_name="wave C, the net", context_tokens=48210)
    logged(db_path, MAIN_AGENT_ID, "14:01:04", title=SKILL_TITLE,
           message="notes")
    logged(db_path, MAIN_AGENT_ID, "14:01:05", title=SKILL_TITLE,
           message="todo")
    logged(db_path, "sub00001", "14:02:09", model="claude-sonnet-5",
           agent_name="Explore", parent_agent_id=MAIN_AGENT_ID,
           context_tokens=12800)
    logged(db_path, "grand001", "14:03:00", model="claude-sonnet-5",
           parent_agent_id="sub00001")
    logged(db_path, "skillonly", "14:05:00", title=SKILL_TITLE,
           message="worktree", parent_agent_id=MAIN_AGENT_ID,
           model="claude-haiku-4-5-20251001")
    return db_path


def rendered(db_path):
    """The page for that database, as the panel would write it."""
    poll = session_poll.poll(db_path, SESSION_ID)
    return session_page.render(session_tree.build(SESSION_ID, poll),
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


def G_a_tree_with_no_reads_passed_W_the_page_is_rendered_T_the_reads_table_says_none_were_passed():
    # given - a caller holding only a tree still gets a page
    db_path = populated_db("page_tree_only")
    tree = session_tree.build(SESSION_ID, session_poll.poll(db_path,
                                                            SESSION_ID))

    # when
    page = session_page.render(tree)

    # then
    assert "No individual reads were passed to this page." in page
    assert 'href="#reads' not in page


def G_a_database_beside_a_logs_directory_W_the_page_path_is_asked_T_it_sits_beside_the_database():
    # given
    db_path = create_test_db("page_path")

    # when
    path = session_page.page_path(db_path, SESSION_ID)

    # then
    assert os.path.dirname(path) == os.path.dirname(os.path.abspath(db_path))
    assert os.path.basename(path) == "session-{}.html".format(SESSION_ID)


def G_a_session_id_holding_a_path_separator_W_the_page_path_is_asked_T_it_cannot_traverse():
    # given
    db_path = create_test_db("page_path_traversal")

    # when
    path = session_page.page_path(db_path, "../../etc/passwd")

    # then
    assert os.path.dirname(path) == os.path.dirname(os.path.abspath(db_path))
    assert os.path.basename(path) == "session-..-..-etc-passwd.html"


def G_a_page_path_W_a_url_is_asked_for_an_agent_T_it_carries_that_agent_s_anchor():
    # when
    address = session_page.url("/logs/session-abc.html", "sub00001")

    # then
    assert address == "file:///logs/session-abc.html#sub00001"


def G_a_page_path_W_a_url_is_asked_for_the_main_thread_T_it_carries_the_fixed_word():
    # given - MAIN_AGENT_ID is spaces and dashes, which safe_name would flatten
    # into something no more readable than a word

    # when
    address = session_page.url("/logs/session-abc.html", MAIN_AGENT_ID)

    # then
    assert address.endswith("#main")


def G_a_page_path_W_a_url_is_asked_for_no_agent_T_it_is_the_page_itself():
    # when
    address = session_page.url("/logs/session-abc.html")

    # then
    assert address == "file:///logs/session-abc.html"


def G_a_page_path_holding_a_space_and_a_hash_W_a_url_is_asked_T_both_are_escaped():
    # when
    address = session_page.url("/my logs/session-a#b.html")

    # then
    assert address == "file:///my%20logs/session-a%23b.html"


def G_a_writable_directory_W_a_page_is_written_T_it_lands_and_holds_the_rendered_document():
    # given
    db_path = populated_db("page_write")
    path = session_page.page_path(db_path, SESSION_ID)

    # when
    landed = session_page.write(
        path, session_tree.build(SESSION_ID,
                                 session_poll.poll(db_path, SESSION_ID)))

    # then
    assert landed is True
    with open(path, encoding="utf-8") as page:
        assert page.read().startswith("<!DOCTYPE html>")


def G_a_directory_that_does_not_exist_W_a_page_is_written_T_it_reports_false_rather_than_raising():
    # given - a page that could not be written must not take down the panel
    db_path = populated_db("page_write_fails")
    tree = session_tree.build(SESSION_ID, session_poll.poll(db_path,
                                                            SESSION_ID))

    # when
    landed = session_page.write("/no/such/directory/session-x.html", tree)

    # then
    assert landed is False
