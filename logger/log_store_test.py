"""Tests for log_store: the SQLite table log entries are written to.

Naming: G_<premise>_W_<action>_T_<assert>.

Every test writes a real database under ./test_logs and asserts on what is read
back out of it, in the style the rest of the suite uses for real files. Each
gets a database of its own, named after the test, so a row from one never turns
up in another's read and the order of the suite does not matter.

Nothing here may raise. The store is called from hooks that must not disrupt a
session, so a failure is a False or an empty list, and several tests below are
about exactly that.
"""

import os
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta

import log_store
from log_values import UNKNOWN_EFFORT, UNKNOWN_PARENT_AGENT_ID

TEST_LOGS_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "test_logs")
LOGGED_AT = "2026-08-23T14:07:03.482516"


def create_test_db(name):
    """A fresh database path of this test's own, with nothing in it."""
    os.makedirs(TEST_LOGS_ROOT, exist_ok=True)
    db_path = os.path.join(TEST_LOGS_ROOT, "{}.db".format(name))
    for suffix in ("", "-wal", "-shm"):
        if os.path.exists(db_path + suffix):
            os.remove(db_path + suffix)
    return db_path


def write_older_schema(db_path, message="An older message"):
    """A database as an earlier version of this module left it, with one row.

    Spelled out here rather than built by calling the module, because the point
    is the schema this module no longer writes: no model column and no effort
    column. A live app.db is exactly this, so the upgrade path has to be a real
    one and not one the tests arrange for themselves.
    """
    connection = sqlite3.connect(db_path)
    try:
        with connection:
            connection.execute("""
                CREATE TABLE logs (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    logged_at       TEXT NOT NULL,
                    session_id      TEXT,
                    agent_id        TEXT,
                    parent_agent_id TEXT,
                    tag             TEXT NOT NULL,
                    message         TEXT NOT NULL,
                    title           TEXT,
                    subtitle        TEXT
                )
            """)
            connection.execute(
                "INSERT INTO logs (logged_at, tag, message) VALUES (?, ?, ?)",
                (LOGGED_AT, "INFO", message))
    finally:
        connection.close()


def append(db_path, message="Some message", **fields):
    return log_store.append(db_path, log_store.LogRow(
        logged_at=fields.pop("logged_at", LOGGED_AT),
        tag=fields.pop("tag", "INFO"), message=message, **fields))


def G_a_database_that_does_not_exist_W_an_entry_is_appended_T_the_table_is_created_and_holds_it():
    # given
    db_path = create_test_db("creates_table")

    # when
    written = append(db_path, "Some message")

    # then
    assert written is True
    assert os.path.exists(db_path)
    rows = log_store.read_since(db_path, 0)
    assert len(rows) == 1
    assert rows[0].message == "Some message"


def G_every_field_is_given_W_an_entry_is_appended_T_all_of_them_are_read_back():
    # given
    db_path = create_test_db("every_field")

    # when
    append(db_path, "Some message", session_id="session-7",
           agent_id="agent-42", parent_agent_id="agent-1",
           model="claude-sonnet-5", effort="xhigh", tag="ERROR",
           title="Session Start", subtitle="A subtitle")

    # then
    row = log_store.read_since(db_path, 0)[0]
    assert row.logged_at == LOGGED_AT
    assert row.session_id == "session-7"
    assert row.agent_id == "agent-42"
    assert row.parent_agent_id == "agent-1"
    assert row.model == "claude-sonnet-5"
    assert row.effort == "xhigh"
    assert row.tag == "ERROR"
    assert row.message == "Some message"
    assert row.title == "Session Start"
    assert row.subtitle == "A subtitle"


def G_the_optional_fields_are_absent_W_an_entry_is_appended_T_they_are_stored_as_nulls():
    # given
    db_path = create_test_db("nulls")

    # when
    append(db_path, "Some message")

    # then
    row = log_store.read_since(db_path, 0)[0]
    assert row.session_id is None
    assert row.agent_id is None
    assert row.parent_agent_id is None
    assert row.model is None
    assert row.effort is None
    assert row.title is None
    assert row.subtitle is None


def G_a_table_from_before_the_columns_existed_W_an_entry_is_appended_T_the_columns_are_added_and_it_is_stored():
    # given a database with the schema this module shipped before model and
    # effort, holding a row written under it
    db_path = create_test_db("older_schema")
    write_older_schema(db_path)

    # when
    written = append(db_path, "A newer message", model="claude-sonnet-5",
                     effort="xhigh")

    # then
    assert written is True
    older, newer = log_store.read_since(db_path, 0)
    assert (newer.model, newer.effort) == ("claude-sonnet-5", "xhigh")
    assert newer.message == "A newer message"
    assert older.message == "An older message"
    assert (older.model, older.effort) == (None, None)
    assert older.context_tokens is None


def G_a_parent_that_could_not_be_resolved_W_an_entry_is_appended_T_the_marker_is_stored_rather_than_a_null():
    # given
    db_path = create_test_db("unknown_parent")

    # when
    append(db_path, "Some message", parent_agent_id=UNKNOWN_PARENT_AGENT_ID)

    # then
    row = log_store.read_since(db_path, 0)[0]
    assert row.parent_agent_id == UNKNOWN_PARENT_AGENT_ID


def G_nothing_is_stored_W_an_entry_is_appended_T_no_escape_code_reaches_any_column():
    # given
    db_path = create_test_db("no_formatting")

    # when
    append(db_path, "Some message", session_id="session-7",
           title="Session Start")

    # then
    row = log_store.read_since(db_path, 0)[0]
    assert not any("\033" in str(field) for field in row)


def G_three_entries_are_appended_W_the_table_is_read_T_they_come_back_oldest_first_with_rising_ids():
    # given
    db_path = create_test_db("order")

    # when
    append(db_path, "first")
    append(db_path, "second")
    append(db_path, "third")

    # then
    rows = log_store.read_since(db_path, 0)
    assert [row.message for row in rows] == ["first", "second", "third"]
    assert [row.id for row in rows] == sorted(row.id for row in rows)


def G_some_entries_have_been_read_W_read_since_is_given_the_last_id_T_only_the_newer_ones_come_back():
    # given
    db_path = create_test_db("read_since")
    append(db_path, "already seen")
    last_id = log_store.read_since(db_path, 0)[-1].id

    # when
    append(db_path, "new")
    rows = log_store.read_since(db_path, last_id)

    # then
    assert [row.message for row in rows] == ["new"]


def G_nothing_has_been_appended_since_W_read_since_is_given_the_last_id_T_it_reads_nothing():
    # given
    db_path = create_test_db("read_since_empty")
    append(db_path, "only entry")
    last_id = log_store.read_since(db_path, 0)[-1].id

    # when
    rows = log_store.read_since(db_path, last_id)

    # then
    assert rows == []


def G_a_table_with_entries_W_latest_id_is_asked_T_it_is_the_id_of_the_last_one():
    # given
    db_path = create_test_db("latest_id")
    append(db_path, "first")
    append(db_path, "second")

    # when
    latest = log_store.latest_id(db_path)

    # then
    assert latest == log_store.read_since(db_path, 0)[-1].id


def G_a_database_that_does_not_exist_W_latest_id_is_asked_T_it_is_zero():
    # given
    db_path = create_test_db("latest_id_missing")

    # when
    latest = log_store.latest_id(db_path)

    # then
    assert latest == 0


def G_a_database_that_does_not_exist_W_it_is_read_T_nothing_comes_back_and_nothing_raises():
    # given
    db_path = create_test_db("read_missing")

    # when
    rows = log_store.read_since(db_path, 0)

    # then
    assert rows == []


def G_a_reader_ran_first_W_an_entry_is_appended_T_the_read_did_not_create_the_file():
    # given
    db_path = create_test_db("read_only_reader")

    # when
    log_store.read_since(db_path, 0)

    # then
    assert not os.path.exists(db_path)


def G_a_path_that_cannot_be_written_W_an_entry_is_appended_T_it_reports_failure_rather_than_raising():
    # given
    # A plain file standing where the database's directory would have to go,
    # so creating the root fails before SQLite is ever reached.
    os.makedirs(TEST_LOGS_ROOT, exist_ok=True)
    blocking_file = os.path.join(TEST_LOGS_ROOT, "unwritable_root")
    with open(blocking_file, "w") as blocker:
        blocker.write("not a directory")
    db_path = os.path.join(blocking_file, "app.db")

    # when
    written = append(db_path, "Some message")

    # then
    assert written is False


def G_a_file_that_is_not_a_database_W_an_entry_is_appended_T_it_reports_failure_rather_than_raising():
    # given
    db_path = create_test_db("not_a_database")
    with open(db_path, "w") as corrupt:
        corrupt.write("this is not a SQLite file")

    # when
    written = append(db_path, "Some message")

    # then
    assert written is False


def G_two_processes_append_at_once_W_the_table_is_read_T_every_entry_landed():
    # given
    db_path = create_test_db("concurrent")
    entries_per_process = 20

    # when
    processes = [_append_in_subprocess(db_path, name, entries_per_process)
                 for name in ("one", "two")]
    for process in processes:
        assert process.wait(timeout=60) == 0, process.stderr.read()

    # then
    messages = [row.message for row in log_store.read_since(db_path, 0)]
    assert len(messages) == 2 * entries_per_process
    for name in ("one", "two"):
        assert sum(1 for message in messages if message.startswith(name)) == \
            entries_per_process


SKILL_TITLE = "Skill Triggered"

# A fixed "now" for the window tests below, so none of them straddles a real
# second boundary. Every timestamp is written as an offset back from it, the
# way the session panel computes its own cutoff.
NOW = datetime(2026, 8, 30, 14, 7, 3, 482516)


def minutes_ago(count):
    """An ISO timestamp `count` minutes before NOW, as logged_at stores it."""
    return (NOW - timedelta(minutes=count)).isoformat()


def G_two_sessions_logged_inside_the_window_W_the_active_ones_are_asked_for_T_both_come_back():
    # given
    db_path = create_test_db("sessions_active_two")
    append(db_path, "notes", session_id="first", agent_id="aaaa",
           title=SKILL_TITLE, logged_at=minutes_ago(10))
    append(db_path, "todo", session_id="second", agent_id="bbbb",
           title=SKILL_TITLE, logged_at=minutes_ago(2))

    # when
    sessions = log_store.sessions_active_since(db_path, minutes_ago(15))

    # then
    assert sessions == ["first", "second"]


def G_a_session_that_logged_under_another_title_W_the_active_ones_are_asked_for_T_it_comes_back_too():
    # given - any row is activity. This used to be filtered to Skill
    # Triggered, which meant a session that had started and was working
    # showed nothing on the panel until it happened to reach for a skill.
    db_path = create_test_db("sessions_active_other_title")
    append(db_path, "started", session_id="starter", agent_id="aaaa",
           title="Session Start", logged_at=minutes_ago(1))
    append(db_path, "notes", session_id="skiller", agent_id="bbbb",
           title=SKILL_TITLE, logged_at=minutes_ago(1))

    # then
    assert log_store.sessions_active_since(db_path, minutes_ago(15)) == \
        ["starter", "skiller"]


def G_a_session_that_last_logged_before_the_window_W_the_active_ones_are_asked_for_T_it_is_left_out():
    # given
    db_path = create_test_db("sessions_active_stale")
    append(db_path, "notes", session_id="stale", agent_id="aaaa",
           title=SKILL_TITLE, logged_at=minutes_ago(40))
    append(db_path, "todo", session_id="fresh", agent_id="bbbb",
           title=SKILL_TITLE, logged_at=minutes_ago(1))

    # when
    sessions = log_store.sessions_active_since(db_path, minutes_ago(15))

    # then
    assert sessions == ["fresh"]


def G_an_old_session_still_logging_and_a_new_one_W_the_active_ones_are_asked_for_T_the_older_session_is_first():
    # given - ordered by each session's first row ever, so the order holds as
    # the window slides and a new session appears below.
    db_path = create_test_db("sessions_active_order")
    append(db_path, "notes", session_id="started_first", agent_id="aaaa",
           title=SKILL_TITLE, logged_at=minutes_ago(90))
    append(db_path, "todo", session_id="started_second", agent_id="bbbb",
           title=SKILL_TITLE, logged_at=minutes_ago(5))
    append(db_path, "worktree", session_id="started_first", agent_id="aaaa",
           title=SKILL_TITLE, logged_at=minutes_ago(1))

    # when
    sessions = log_store.sessions_active_since(db_path, minutes_ago(15))

    # then
    assert sessions == ["started_first", "started_second"]


def G_rows_missing_either_id_W_the_active_ones_are_asked_for_T_they_are_dropped():
    # given - both halves of the predicate. A row that cannot say which
    # session it came from has no session to put on the panel, and one that
    # cannot say which agent has nothing for the tree under it to hang.
    db_path = create_test_db("sessions_active_null_ids")
    append(db_path, "notes", agent_id="aaaa", logged_at=minutes_ago(1))
    append(db_path, "notes", session_id="", agent_id="bbbb",
           logged_at=minutes_ago(1))
    append(db_path, "notes", session_id="no_agent", logged_at=minutes_ago(1))
    append(db_path, "notes", session_id="empty_agent", agent_id="",
           logged_at=minutes_ago(1))
    append(db_path, "todo", session_id="real", agent_id="cccc",
           logged_at=minutes_ago(1))

    # when
    sessions = log_store.sessions_active_since(db_path, minutes_ago(15))

    # then
    assert sessions == ["real"]


def G_a_database_that_does_not_exist_W_the_active_ones_are_asked_for_T_it_is_no_sessions_and_nothing_raises():
    # given
    db_path = create_test_db("sessions_active_missing_database")

    # when
    sessions = log_store.sessions_active_since(db_path, minutes_ago(15))

    # then
    assert sessions == []
    assert not os.path.exists(db_path)


def G_two_agents_on_two_models_W_the_models_are_asked_for_T_each_comes_back_with_its_own():
    # given
    db_path = create_test_db("models_by_agent_two")
    append(db_path, session_id="one", agent_id="aaaa", model="claude-opus-5")
    append(db_path, session_id="one", agent_id="bbbb", model="sonnet")

    # when
    models = log_store.models_by_agent(db_path, "one")

    # then
    assert {(row.agent_id, row.model) for row in models} == {
        ("aaaa", "claude-opus-5"), ("bbbb", "sonnet")}


def G_an_agent_logged_the_same_model_many_times_W_the_models_are_asked_for_T_it_is_one_row():
    # given - model is on every row an agent writes, so a busy agent would
    # otherwise come back once per row it ever logged.
    db_path = create_test_db("models_by_agent_folded")
    for _ in range(4):
        append(db_path, session_id="one", agent_id="aaaa", model="sonnet")

    # when
    models = log_store.models_by_agent(db_path, "one")

    # then
    assert [(row.agent_id, row.model) for row in models] == [
        ("aaaa", "sonnet")]
    assert models[0].last_id == 4


def G_an_agent_whose_rows_disagree_W_the_models_are_asked_for_T_both_values_come_back():
    # given - which of the two wins is session_tree's judgement, so this hands
    # over everything the rows said rather than picking here.
    db_path = create_test_db("models_by_agent_disagree")
    append(db_path, session_id="one", agent_id="aaaa")
    append(db_path, session_id="one", agent_id="aaaa", model="opus")

    # when
    models = log_store.models_by_agent(db_path, "one")

    # then
    assert {row.model for row in models} == {None, "opus"}


def G_two_agents_at_two_efforts_W_the_efforts_are_asked_for_T_each_comes_back_with_its_own():
    # given
    db_path = create_test_db("efforts_by_agent_two")
    append(db_path, session_id="one", agent_id="aaaa", effort="xhigh")
    append(db_path, session_id="one", agent_id="bbbb", effort="none")

    # when
    efforts = log_store.efforts_by_agent(db_path, "one")

    # then
    assert {(row.agent_id, row.effort) for row in efforts} == {
        ("aaaa", "xhigh"), ("bbbb", "none")}


def G_an_agent_whose_effort_was_observed_late_W_the_efforts_are_asked_for_T_both_values_come_back():
    # given - the ordinary shape of a subagent: nothing had observed the child
    # when its first row was written. Which of the two wins is agent_claims'.
    db_path = create_test_db("efforts_by_agent_disagree")
    append(db_path, session_id="one", agent_id="aaaa",
           effort=UNKNOWN_EFFORT, model="claude-sonnet-5")
    append(db_path, session_id="one", agent_id="aaaa", effort="low",
           model="claude-sonnet-5")

    # when
    efforts = log_store.efforts_by_agent(db_path, "one")

    # then
    assert {row.effort for row in efforts} == {UNKNOWN_EFFORT, "low"}


def G_an_agent_whose_model_was_observed_late_W_the_efforts_are_asked_for_T_its_one_effort_is_one_row():
    # given - the reason this is not a widening of the models query: grouping
    # by both columns would split one effort across two models, and the models
    # fold picks between rows on whether they name a model
    db_path = create_test_db("efforts_by_agent_not_split_by_model")
    append(db_path, session_id="one", agent_id="aaaa", effort="low")
    append(db_path, session_id="one", agent_id="aaaa", effort="low",
           model="claude-sonnet-5")

    # when
    efforts = log_store.efforts_by_agent(db_path, "one")

    # then
    assert [(row.agent_id, row.effort) for row in efforts] == [("aaaa", "low")]


def G_another_session_also_logged_W_one_session_is_asked_for_T_only_its_agents_come_back():
    # given
    db_path = create_test_db("models_by_agent_one_session")
    append(db_path, session_id="one", agent_id="aaaa", model="sonnet")
    append(db_path, session_id="two", agent_id="bbbb", model="opus")

    # when
    models = log_store.models_by_agent(db_path, "one")

    # then
    assert [row.agent_id for row in models] == ["aaaa"]


def G_a_row_with_no_agent_id_W_the_models_are_asked_for_T_it_is_dropped():
    # given - a per-agent view has nowhere to put a row that cannot say which
    # agent it came from, the same rule messages_by_agent follows.
    db_path = create_test_db("models_by_agent_no_agent")
    append(db_path, session_id="one", model="sonnet")
    append(db_path, session_id="one", agent_id="", model="opus")

    # when
    models = log_store.models_by_agent(db_path, "one")

    # then
    assert models == []


def G_a_database_that_does_not_exist_W_the_models_are_asked_for_T_it_is_no_rows():
    # given - a panel that cannot reach the table draws one frame with every
    # model unknown, and then polls again.
    db_path = create_test_db("models_by_agent_missing")

    # when
    models = log_store.models_by_agent(db_path, "one")

    # then
    assert models == []


def _append_in_subprocess(db_path, name, count):
    """A second process appending to the same database, as two hooks would."""
    script = (
        "import sys; sys.path.insert(0, {logger!r})\n"
        "import log_store\n"
        "for index in range({count}):\n"
        "    assert log_store.append({db!r}, log_store.LogRow(\n"
        "        logged_at={at!r}, tag='INFO',\n"
        "        message='{name}-%d' % index))\n"
    ).format(logger=os.path.dirname(os.path.abspath(__file__)), count=count,
             db=db_path, at=LOGGED_AT, name=name)
    return subprocess.Popen([sys.executable, "-c", script],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True)


# --- How full each agent's context was -------------------------------------

def declared_type(db_path, column):
    """What SQLite says the column is declared as, whichever way it was made."""
    connection = sqlite3.connect(db_path)
    try:
        return {row[1]: row[2]
                for row in connection.execute("PRAGMA table_info(logs)")
                }.get(column)
    finally:
        connection.close()


def G_a_context_is_given_W_an_entry_is_appended_T_it_is_read_back_as_a_number():
    # given
    db_path = create_test_db("context_stored")

    # when
    append(db_path, "Some message", context_tokens=383412)

    # then a number and not the text of one, so a comparison is a comparison
    row = log_store.read_since(db_path, 0)[0]
    assert row.context_tokens == 383412


def G_nothing_measured_the_context_W_an_entry_is_appended_T_it_is_null_and_not_a_zero():
    # given
    db_path = create_test_db("context_unmeasured")

    # when
    append(db_path, "Some message")

    # then NULL means "nothing measured", where a 0 would claim an empty window
    assert log_store.read_since(db_path, 0)[0].context_tokens is None


def G_a_fresh_table_W_the_schema_is_made_T_the_context_column_is_an_integer():
    # given
    db_path = create_test_db("context_type_fresh")

    # when
    append(db_path, "Some message")

    # then
    assert declared_type(db_path, "context_tokens") == "INTEGER"


def G_a_table_from_before_the_column_W_it_is_migrated_T_the_added_column_is_an_integer():
    # given - the trap this is here for: every column added before this one was
    # TEXT, and a number in a TEXT column compares as text.
    db_path = create_test_db("context_type_migrated")
    write_older_schema(db_path)

    # when
    append(db_path, "A newer message", context_tokens=120000)

    # then
    assert declared_type(db_path, "context_tokens") == "INTEGER"
    assert log_store.read_since(db_path, 0)[1].context_tokens == 120000


def G_two_agents_were_measured_W_the_contexts_are_asked_for_T_each_comes_back_with_its_own():
    # given
    db_path = create_test_db("context_by_agent_two")
    append(db_path, session_id="one", agent_id="aaaa", context_tokens=90000)
    append(db_path, session_id="one", agent_id="bbbb", context_tokens=12000)

    # when
    contexts = log_store.context_by_agent(db_path, "one")

    # then
    assert {(row.agent_id, row.context_tokens) for row in contexts} == {
        ("aaaa", 90000), ("bbbb", 12000)}


def G_an_agent_was_measured_many_times_W_the_contexts_are_asked_for_T_only_the_newest_comes_back():
    # given a window that grew and was then compacted - unlike a model or a
    # name, two values here are two measurements rather than a disagreement,
    # so the store folds them instead of handing both over.
    db_path = create_test_db("context_by_agent_newest")
    for tokens in (40000, 180000, 24000):
        append(db_path, session_id="one", agent_id="aaaa",
               context_tokens=tokens)

    # when
    contexts = log_store.context_by_agent(db_path, "one")

    # then
    assert [(row.agent_id, row.context_tokens) for row in contexts] == [
        ("aaaa", 24000)]


def G_the_newest_row_measured_nothing_W_the_contexts_are_asked_for_T_the_last_measured_one_answers():
    # given a File Read row written before that agent's turn reached the disk
    db_path = create_test_db("context_by_agent_null_last")
    append(db_path, session_id="one", agent_id="aaaa", context_tokens=51000)
    append(db_path, session_id="one", agent_id="aaaa")

    # then a NULL does not win, so a figure on the panel does not blink out
    assert [row.context_tokens
            for row in log_store.context_by_agent(db_path, "one")] == [51000]


def G_an_agent_was_never_measured_W_the_contexts_are_asked_for_T_it_is_absent():
    # given an agent Claude Code started internally, which has no transcript
    db_path = create_test_db("context_by_agent_never")
    append(db_path, session_id="one", agent_id="aaaa", context_tokens=7000)
    append(db_path, session_id="one", agent_id="bbbb")

    # when
    contexts = log_store.context_by_agent(db_path, "one")

    # then absent rather than present with a None - the panel prints `null`
    assert [row.agent_id for row in contexts] == ["aaaa"]


def G_another_session_was_measured_W_the_contexts_are_asked_for_T_only_this_ones_come_back():
    # given
    db_path = create_test_db("context_by_agent_one_session")
    append(db_path, session_id="one", agent_id="aaaa", context_tokens=7000)
    append(db_path, session_id="two", agent_id="bbbb", context_tokens=9000)

    # when
    contexts = log_store.context_by_agent(db_path, "one")

    # then
    assert [row.agent_id for row in contexts] == ["aaaa"]


def G_a_row_with_no_agent_id_W_the_contexts_are_asked_for_T_it_is_dropped():
    # given
    db_path = create_test_db("context_by_agent_no_agent")
    append(db_path, session_id="one", context_tokens=7000)
    append(db_path, session_id="one", agent_id="", context_tokens=8000)

    # when / then a row that cannot say who was measured has nowhere to go
    assert log_store.context_by_agent(db_path, "one") == []


def G_a_database_that_does_not_exist_W_the_contexts_are_asked_for_T_it_is_no_rows():
    # given
    db_path = create_test_db("context_by_agent_missing")

    # when
    contexts = log_store.context_by_agent(db_path, "one")

    # then
    assert contexts == []
    assert not os.path.exists(db_path)
