"""Characterization tests for session_page: where the page goes, and its URL.

Naming: G_<premise>_W_<action>_T_<assert>.

The file half. What the page says is session_page_format.py's and is pinned
byte for byte there; what is asserted here is the part that touches the
filesystem — the name built from a session id that came from argv, the
`file://` URL a panel puts behind a four-character id, and the atomic write
that must report False rather than raise.

The traversal test is the one worth keeping honest. `page_path` names a file
after an argument, so a session id of `../../etc/passwd` is a thing a person
can type; what stops it is `safe_name` plus the resolved-path check inside
`write`, and both are asserted rather than assumed.
"""

import os
import shutil

import file_read_store
import log_store
import session_page
import session_poll
import session_tree
from log_values import MAIN_AGENT_ID

TEST_LOGS_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "test_logs")

SESSION_ID = "aaaa1111-bbbb-2222-cccc-333333333333"

DAY = "2026-08-30T"


def create_test_db(name):
    """A fresh database in a directory of this test's own, with nothing in it.

    Its own directory because `page_path` names the page from the database's
    directory: tests sharing a directory share a page file, and then a stale
    one an earlier test — or an earlier run — left behind is what answers
    `os.path.exists` for a write that never landed.
    """
    directory = os.path.join(TEST_LOGS_ROOT, name)
    shutil.rmtree(directory, ignore_errors=True)
    os.makedirs(directory)
    return os.path.join(directory, "{}.db".format(name))


def populated_db(name):
    """One session with a main thread that read, and one subagent that did."""
    db_path = create_test_db(name)
    for clock, agent_id, parent in (("14:01:07", MAIN_AGENT_ID, None),
                                    ("14:02:11", "sub00001", MAIN_AGENT_ID)):
        file_read_store.append(db_path, file_read_store.Read(
            read_at=DAY + clock, session_id=SESSION_ID, agent_id=agent_id,
            parent_agent_id=parent, tool_name="Read",
            file_path="notes/codeStandards.md", sonnet_tokens=1200,
            opus_tokens=1560))
    log_store.append(db_path, log_store.LogRow(
        logged_at=DAY + "14:00:59", tag="INFO", message="started",
        session_id=SESSION_ID, agent_id=MAIN_AGENT_ID, title="Session Start",
        model="claude-opus-5", session_name="wave C, the net"))
    return db_path


def tree_of(db_path):
    """The tree the page would be written from."""
    return session_tree.build(SESSION_ID,
                              session_poll.poll(db_path, SESSION_ID))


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
    landed = session_page.write(path, tree_of(db_path))

    # then
    assert landed is True
    with open(path, encoding="utf-8") as page:
        assert page.read().startswith("<!DOCTYPE html>")


def G_a_page_already_written_W_it_is_written_again_T_no_temporary_file_is_left_behind():
    # given - the write is atomic, so a browser reading it sees one or the other
    db_path = populated_db("page_rewrite")
    path = session_page.page_path(db_path, SESSION_ID)
    session_page.write(path, tree_of(db_path))

    # when
    landed = session_page.write(path, tree_of(db_path))

    # then
    assert landed is True
    assert not os.path.exists(path + ".tmp")


def G_a_directory_that_does_not_exist_W_a_page_is_written_T_it_reports_false_rather_than_raising():
    # given - a page that could not be written must not take down the panel
    db_path = populated_db("page_write_fails")

    # when
    landed = session_page.write("/no/such/directory/session-x.html",
                                tree_of(db_path))

    # then
    assert landed is False


def G_a_frame_holding_two_sessions_W_their_pages_are_refreshed_T_each_gets_a_file_of_its_own():
    # given - an agent id is only unique inside its own session, so the pages
    # cannot be shared
    db_path = populated_db("pages_two_sessions")
    file_read_store.append(db_path, file_read_store.Read(
        read_at=DAY + "14:03:00", session_id="other", agent_id=MAIN_AGENT_ID,
        tool_name="Read", file_path="a.py", sonnet_tokens=10, opus_tokens=13))
    pages = session_page.Pages(db_path)

    # when
    pages.refresh([(SESSION_ID, session_poll.poll(db_path, SESSION_ID)),
                   ("other", session_poll.poll(db_path, "other"))])

    # then
    assert sorted(os.path.basename(path) for path in pages.paths()) == [
        "session-aaaa1111-bbbb-2222-cccc-333333333333.html",
        "session-other.html"]
    assert all(os.path.exists(path) for path in pages.paths())


def G_a_page_for_one_session_W_a_url_is_asked_for_an_agent_in_it_T_it_points_into_that_session_s_file():
    # given
    db_path = populated_db("pages_url_for")
    pages = session_page.Pages(db_path)

    # when
    address = pages.url_for(SESSION_ID)("sub00001")

    # then
    assert address.endswith(
        "session-aaaa1111-bbbb-2222-cccc-333333333333.html#sub00001")


def G_a_pages_asked_twice_for_one_session_W_the_second_url_is_asked_T_it_is_the_same_file():
    # given - writers are made on demand and then kept
    db_path = populated_db("pages_kept")
    pages = session_page.Pages(db_path)
    first = pages.url_for(SESSION_ID)("sub00001")

    # when
    second = pages.url_for(SESSION_ID)("sub00001")

    # then
    assert first == second
    assert len(pages.paths()) == 1
