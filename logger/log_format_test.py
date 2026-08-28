"""Tests for log_format: what a row from the log table prints as.

Naming: G_<premise>_W_<action>_T_<assert>.

Nothing here touches a database: a row is a namedtuple, so the formatter can
be driven directly.

An entry with no title prints two lines: the time alone, then the ids line,
then the tag/message line — three lines total. An entry with a title prints
the time and title together as a banner (blank line, dashes, "<time> <title>",
dashes) in place of the bare time line. The ids line reads
id=<agent id> | session=<session id> | parent=<parent agent id> |
model=<model> | effort=<effort>, and the last line reads <tag> -> <message>.
The separators and the placeholders that stand in for a NULL or an unobserved
value are coloured, so the expected strings below embed the escape codes.
"""

import log_format
from log_store import (Entry, MAIN_AGENT_ID, PARENT_CLAIM_CONTRADICTED,
                       PARENT_CLAIM_NOT_FOUND, UNKNOWN_EFFORT, UNKNOWN_MODEL,
                       UNKNOWN_PARENT_AGENT_ID)

SESSION_ID = "session-7"
AGENT_ID = "agent-42"
PARENT_AGENT_ID = "agent-1"
MODEL = "claude-sonnet-5"
EFFORT = "xhigh"
LOGGED_AT = "2026-08-23T14:07:03.482516"
LOGGED_AT_PRETTY = "23Aug26-14:07:03:482516"

# The palette is spelled out here instead of imported from log_format, so that
# a changed colour fails these tests rather than being followed silently. The
# sentinel is imported, because that one is a contract between the store and
# its callers, not a colour.
RESET = "\033[0m"
RED = "\033[38;5;9m"
GRAY = "\033[38;5;244m"
DARK_BROWN = "\033[38;5;94m"
GREEN = "\033[38;5;10m"
DARK_GREEN = "\033[38;5;28m"
BLACK = "\033[38;5;16m"
YELLOW = "\033[38;5;11m"
INDENT = "    "
SEPARATOR = DARK_BROWN + " | " + RESET
ARROW = DARK_BROWN + " -> " + RESET
MISSING_SESSION_ID = RED + "ERROR_MISSING_SESSION_ID" + RESET
MISSING_AGENT_ID = RED + "ERROR_MISSING_AGENT_ID" + RESET
MISSING_PARENT_AGENT_ID = GRAY + "null" + RESET
UNRESOLVED_PARENT_AGENT_ID = RED + UNKNOWN_PARENT_AGENT_ID + RESET
MISSING_MODEL = GRAY + "null" + RESET
MISSING_EFFORT = GRAY + "null" + RESET
UNOBSERVED_MODEL = RED + UNKNOWN_MODEL + RESET
UNOBSERVED_EFFORT = RED + UNKNOWN_EFFORT + RESET


def entry(message="Some message", session_id=SESSION_ID, agent_id=AGENT_ID,
          parent_agent_id=PARENT_AGENT_ID, model=MODEL, effort=EFFORT,
          tag="INFO", title=None, subtitle=None, logged_at=LOGGED_AT, id=1):
    return Entry(id=id, logged_at=logged_at, session_id=session_id,
                 agent_id=agent_id, parent_agent_id=parent_agent_id,
                 model=model, effort=effort, tag=tag, message=message,
                 title=title, subtitle=subtitle)


def ids_line(session_id=SESSION_ID, agent_id=AGENT_ID,
             parent_agent_id=PARENT_AGENT_ID, model=MODEL, effort=EFFORT):
    """The full id line: id, session, parent, model, effort."""
    return "id={}{}session={}{}parent={}{}model={}{}effort={}".format(
        agent_id, SEPARATOR, session_id, SEPARATOR, parent_agent_id,
        SEPARATOR, model, SEPARATOR, effort)


def tag_message_line(message, tag="INFO"):
    return "{}{}{}".format(tag, ARROW, message)


def G_a_row_has_no_title_and_no_subtitle_W_it_is_formatted_T_it_prints_time_ids_then_tag_and_message():
    # given a root row, so indentation stays out of a test that is about line
    # shape rather than depth
    row = entry(message="Some message", parent_agent_id=None)

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines == [
        LOGGED_AT_PRETTY,
        ids_line(parent_agent_id=MISSING_PARENT_AGENT_ID),
        tag_message_line("Some message"),
    ]


def G_every_field_is_present_W_the_ids_line_is_formatted_T_they_sit_in_id_session_parent_model_effort_order():
    # given
    row = entry()

    # when
    line = log_format.format_ids(row)

    # then
    assert line == ids_line()


def G_an_agent_id_is_present_W_the_ids_line_is_formatted_T_it_is_the_first_field():
    # given
    row = entry()

    # when
    line = log_format.format_ids(row)

    # then
    assert line.startswith("id=" + AGENT_ID + SEPARATOR)


def G_the_session_id_is_null_W_the_ids_line_is_formatted_T_it_prints_as_the_missing_id_error():
    # given
    row = entry(session_id=None)

    # when
    line = log_format.format_ids(row)

    # then
    assert line == ids_line(session_id=MISSING_SESSION_ID)


def G_the_agent_id_is_null_W_the_ids_line_is_formatted_T_it_prints_as_the_missing_id_error():
    # given
    row = entry(agent_id=None)

    # when
    line = log_format.format_ids(row)

    # then
    assert line == ids_line(agent_id=MISSING_AGENT_ID)


def G_the_parent_agent_id_is_null_W_the_ids_line_is_formatted_T_it_prints_as_null():
    # given
    row = entry(parent_agent_id=None)

    # when
    line = log_format.format_ids(row)

    # then
    assert line == ids_line(parent_agent_id=MISSING_PARENT_AGENT_ID)


def G_the_parent_agent_id_is_the_unknown_marker_W_the_ids_line_is_formatted_T_it_prints_as_that_marker():
    # given
    row = entry(parent_agent_id=UNKNOWN_PARENT_AGENT_ID)

    # when
    line = log_format.format_ids(row)

    # then
    assert line == ids_line(parent_agent_id=UNRESOLVED_PARENT_AGENT_ID)


def G_the_parent_agent_id_names_a_specific_unknown_cause_W_the_ids_line_is_formatted_T_it_prints_that_cause_in_red():
    # given the two markers that name why the claim came up empty, rather than
    # collapsing every cause into the one generic marker
    claim_not_found = entry(parent_agent_id=PARENT_CLAIM_NOT_FOUND)
    claim_contradicted = entry(parent_agent_id=PARENT_CLAIM_CONTRADICTED)

    # when
    not_found_line = log_format.format_ids(claim_not_found)
    contradicted_line = log_format.format_ids(claim_contradicted)

    # then
    assert RED + PARENT_CLAIM_NOT_FOUND + RESET in not_found_line
    assert RED + PARENT_CLAIM_CONTRADICTED + RESET in contradicted_line


def G_an_unresolved_and_an_absent_parent_W_both_are_formatted_T_the_unknown_marker_is_red_and_the_absent_parent_grey():
    # given
    unresolved = entry(parent_agent_id=UNKNOWN_PARENT_AGENT_ID)
    absent = entry(parent_agent_id=None)

    # when
    unresolved_line = log_format.format_ids(unresolved)
    absent_line = log_format.format_ids(absent)

    # then
    assert "\033[38;5;9mUNKNOWN_PARENT_AGENT_ID\033[0m" in unresolved_line
    assert "\033[38;5;244mnull\033[0m" not in unresolved_line
    assert "\033[38;5;244mnull\033[0m" in absent_line


def G_the_model_and_effort_are_null_W_the_ids_line_is_formatted_T_both_print_as_null():
    # given a hand written entry, which says nothing about either
    row = entry(model=None, effort=None)

    # when
    line = log_format.format_ids(row)

    # then
    assert line == ids_line(model=MISSING_MODEL, effort=MISSING_EFFORT)


def G_neither_the_model_nor_the_effort_was_observed_W_the_ids_line_is_formatted_T_both_markers_print():
    # given
    row = entry(model=UNKNOWN_MODEL, effort=UNKNOWN_EFFORT)

    # when
    line = log_format.format_ids(row)

    # then
    assert line == ids_line(model=UNOBSERVED_MODEL, effort=UNOBSERVED_EFFORT)


def G_an_unobserved_and_an_absent_model_W_both_are_formatted_T_the_marker_is_red_and_the_absent_one_grey():
    # given
    unobserved = entry(model=UNKNOWN_MODEL, effort=UNKNOWN_EFFORT)
    absent = entry(model=None, effort=None)

    # when
    unobserved_line = log_format.format_ids(unobserved)
    absent_line = log_format.format_ids(absent)

    # then
    assert "\033[38;5;9mUNKNOWN_MODEL\033[0m" in unobserved_line
    assert "\033[38;5;9mUNKNOWN_EFFORT\033[0m" in unobserved_line
    assert "\033[38;5;244mnull\033[0m" not in unobserved_line
    assert absent_line.count("\033[38;5;244mnull\033[0m") == 2


def G_a_model_takes_no_effort_parameter_W_the_ids_line_is_formatted_T_none_prints_uncoloured():
    # given the stored answer for an agent whose model has no effort at all
    row = entry(effort="none")

    # when
    line = log_format.format_ids(row)

    # then
    assert line == ids_line(effort="none")
    assert "\033[38;5;9mnone\033[0m" not in line


def G_every_id_is_null_W_the_ids_line_is_formatted_T_the_line_holds_both_errors_and_null():
    # given
    row = entry(session_id=None, agent_id=None, parent_agent_id=None)

    # when
    line = log_format.format_ids(row)

    # then
    assert line == ids_line(session_id=MISSING_SESSION_ID,
                            agent_id=MISSING_AGENT_ID,
                            parent_agent_id=MISSING_PARENT_AGENT_ID)


def G_every_id_is_null_W_the_ids_line_is_formatted_T_the_error_ids_are_red_and_the_null_parent_is_grey():
    # given
    row = entry(session_id=None, agent_id=None, parent_agent_id=None)

    # when
    line = log_format.format_ids(row)

    # then
    assert "\033[38;5;9mERROR_MISSING_SESSION_ID\033[0m" in line
    assert "\033[38;5;9mERROR_MISSING_AGENT_ID\033[0m" in line
    assert "\033[38;5;244mnull\033[0m" in line


def G_an_ids_line_is_formatted_W_the_line_is_read_T_all_separators_are_dark_brown():
    # given
    row = entry()

    # when
    line = log_format.format_ids(row)

    # then
    assert line.count("\033[38;5;94m | \033[0m") == 4


def G_every_id_is_present_W_the_ids_line_is_formatted_T_the_ids_stay_uncoloured():
    # given
    row = entry()

    # when
    line = log_format.format_ids(row)

    # then
    uncoloured = line.replace(SEPARATOR, " | ")
    assert "\033[" not in uncoloured
    assert uncoloured == (
        "id=agent-42 | session=session-7 | parent=agent-1"
        " | model=claude-sonnet-5 | effort=xhigh")


def G_a_row_has_a_title_with_no_colour_W_it_is_formatted_T_the_time_and_title_share_a_line_wrapped_in_dashes():
    # given a root row, so indentation stays out of a test that is about the
    # dashes rather than depth
    title = "My Title Yes"
    row = entry(title=title, parent_agent_id=None)
    text = LOGGED_AT_PRETTY + " " + title

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines[0] == ""
    assert lines[1] == "-" * len(text)
    assert lines[2] == text
    assert lines[3] == "-" * len(text)
    assert lines[4] == ids_line(parent_agent_id=MISSING_PARENT_AGENT_ID)
    assert lines[5] == tag_message_line("Some message")


def G_a_title_this_project_gives_no_colour_W_it_is_formatted_T_the_block_stays_uncoloured():
    # given a root row, so indentation stays out of a test that is about
    # colour rather than depth
    row = entry(title="Subagent Spawned", parent_agent_id=None)
    text = LOGGED_AT_PRETTY + " Subagent Spawned"

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines[1:4] == ["-" * len(text), text, "-" * len(text)]


def G_a_title_has_a_colour_W_it_is_formatted_T_the_time_title_and_both_rules_of_dashes_are_painted():
    # given a root row, so indentation stays out of a test that is about
    # colour rather than depth
    title = "Session Start"
    row = entry(title=title, parent_agent_id=None)
    text = LOGGED_AT_PRETTY + " " + title

    # when
    lines = log_format.format_entry(row)

    # then
    dashes = "-" * len(text)
    assert lines[1] == GREEN + dashes + RESET
    assert lines[2] == GREEN + text + RESET
    assert lines[3] == GREEN + dashes + RESET


def G_a_title_has_a_colour_W_it_is_formatted_T_the_escape_codes_do_not_widen_the_dashes():
    # given a root row, so indentation stays out of a test that is about the
    # dashes rather than depth
    title = "Session Start"
    row = entry(title=title, parent_agent_id=None)
    text = LOGGED_AT_PRETTY + " " + title

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines[1].replace(GREEN, "").replace(RESET, "") == "-" * len(text)


def G_a_session_opening_and_a_subagent_opening_W_both_are_formatted_T_the_subagent_takes_the_darker_green():
    # given a session start at the root and a subagent start one level under it
    session = entry(title="Session Start", parent_agent_id=None)
    subagent = entry(title="Subagent Start", parent_agent_id=MAIN_AGENT_ID)

    # when
    session_lines = log_format.format_entry(session)
    subagent_lines = log_format.format_entry(subagent)

    # then
    assert session_lines[2] == GREEN + LOGGED_AT_PRETTY + " Session Start" + RESET
    assert subagent_lines[2] == (
        INDENT + DARK_GREEN + LOGGED_AT_PRETTY + " Subagent Start" + RESET)


def G_work_finishing_and_a_guardrail_violation_W_both_are_formatted_T_one_is_grey_and_the_other_red():
    # given root rows, so indentation stays out of a test that is about
    # colour rather than depth
    done = entry(title="Subagent Work Done", parent_agent_id=None)
    violation = entry(title="Guardrail Violation", parent_agent_id=None)

    # when
    done_lines = log_format.format_entry(done)
    violation_lines = log_format.format_entry(violation)

    # then
    assert done_lines[2] == GRAY + LOGGED_AT_PRETTY + " Subagent Work Done" + RESET
    assert violation_lines[2] == RED + LOGGED_AT_PRETTY + " Guardrail Violation" + RESET


def G_a_subagent_and_the_main_agent_finishing_a_turn_W_both_are_formatted_T_both_are_grey():
    # given root rows, so indentation stays out of a test that is about
    # colour rather than depth
    subagent = entry(title="Subagent Work Done", parent_agent_id=None)
    main_agent = entry(title="Main Agent Work Done", parent_agent_id=None)

    # when
    subagent_lines = log_format.format_entry(subagent)
    main_agent_lines = log_format.format_entry(main_agent)

    # then
    assert subagent_lines[2] == GRAY + LOGGED_AT_PRETTY + " Subagent Work Done" + RESET
    assert main_agent_lines[2] == GRAY + LOGGED_AT_PRETTY + " Main Agent Work Done" + RESET


def G_a_skill_invocation_W_it_is_formatted_T_the_title_is_yellow():
    # given a root row, so indentation stays out of a test that is about
    # colour rather than depth
    row = entry(title="Skill Triggered", parent_agent_id=None)

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines[2] == YELLOW + LOGGED_AT_PRETTY + " Skill Triggered" + RESET


def G_a_session_opening_and_the_same_session_ending_W_both_are_formatted_T_one_is_green_and_the_other_black():
    # given root rows, so indentation stays out of a test that is about
    # colour rather than depth
    start = entry(title="Session Start", parent_agent_id=None)
    end = entry(title="Session End", parent_agent_id=None)

    # when
    start_lines = log_format.format_entry(start)
    end_lines = log_format.format_entry(end)

    # then
    assert start_lines[2] == GREEN + LOGGED_AT_PRETTY + " Session Start" + RESET
    assert end_lines[2] == BLACK + LOGGED_AT_PRETTY + " Session End" + RESET


def G_a_session_ending_W_it_is_formatted_T_both_rules_of_dashes_are_black_too():
    # given a root row, so indentation stays out of a test that is about the
    # dashes rather than depth
    row = entry(title="Session End", parent_agent_id=None)
    text = LOGGED_AT_PRETTY + " Session End"

    # when
    lines = log_format.format_entry(row)

    # then
    dashes = "-" * len(text)
    assert lines[1] == BLACK + dashes + RESET
    assert lines[3] == BLACK + dashes + RESET


def G_a_row_has_a_subtitle_and_no_title_W_it_is_formatted_T_the_subtitle_sits_between_the_time_and_ids_lines():
    # given a root row, so indentation stays out of a test that is about the
    # subtitle marker rather than depth
    row = entry(subtitle="A subtitle", parent_agent_id=None)

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines == [
        LOGGED_AT_PRETTY,
        "+++ A subtitle +++",
        ids_line(parent_agent_id=MISSING_PARENT_AGENT_ID),
        tag_message_line("Some message"),
    ]


def G_a_row_has_a_title_and_a_subtitle_W_it_is_formatted_T_both_blocks_precede_the_ids_line():
    # given a root row, so indentation stays out of a test that is about
    # block ordering rather than depth
    row = entry(title="Title", subtitle="Subtitle", parent_agent_id=None)
    text = LOGGED_AT_PRETTY + " Title"

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines[:5] == ["", "-" * len(text), text, "-" * len(text),
                        "+++ Subtitle +++"]
    assert lines[5] == ids_line(parent_agent_id=MISSING_PARENT_AGENT_ID)
    assert lines[6] == tag_message_line("Some message")


def G_a_custom_tag_is_on_the_row_W_it_is_formatted_T_the_line_uses_that_tag():
    # given
    row = entry(tag="ERROR")

    # when
    line = log_format.format_tag_message(row)

    # then
    assert line == tag_message_line("Some message", tag="ERROR")


def G_an_iso_timestamp_W_it_is_formatted_T_it_reads_in_the_projects_own_format():
    # given
    logged_at = "2026-08-23T14:07:03.482516"

    # when
    formatted = log_format.format_time(logged_at)

    # then
    assert formatted == "23Aug26-14:07:03:482516"


def G_a_timestamp_that_will_not_parse_W_it_is_formatted_T_it_is_printed_as_it_was_stored():
    # given
    logged_at = "not a time"

    # when
    formatted = log_format.format_time(logged_at)

    # then
    assert formatted == "not a time"
