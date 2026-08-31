"""Tests for log_format: what a row from the log table prints as.

Naming: G_<premise>_W_<action>_T_<assert>.

Nothing here touches a database: a row is a namedtuple, so the formatter can
be driven directly.

An entry with no title prints three lines: the time alone, then the ids line,
then the tag/message line. An entry with a title prints "<time> <title>" in
place of the bare time line — still three lines total, nothing added above or
below it. The ids line reads
<agent id>/<agent name> | <session id>/<session name> | <parent agent id> |
<model>/<effort>, unlabelled and positional, with the agent id and parent
agent id boxed to their last four characters, the session id printed in full
and the two names cut to twenty characters, and the last line reads
<tag> -> <message>, with the tag in the short form
log_format prints it in — INFO as "I" — and the message cut to 50 characters.
The separators and the placeholders that stand in for a NULL or an unobserved
value are coloured, so the expected strings below embed the escape codes.
"""

import log_format
from log_store import Entry
from log_values import (MAIN_AGENT_ID, PARENT_CLAIM_CONTRADICTED,
                        PARENT_CLAIM_NOT_FOUND, UNKNOWN_EFFORT, UNKNOWN_MODEL,
                        UNKNOWN_PARENT_AGENT_ID)

SESSION_ID = "session-7"
SESSION_NAME = "Naming the columns"
AGENT_ID = "agent-42"
AGENT_NAME = "general-purpose"
PARENT_AGENT_ID = "agent-1"
MODEL = "claude-sonnet-5"
EFFORT = "xhigh"
LOGGED_AT = "2026-08-23T14:07:03.482516"
LOGGED_AT_PRETTY = "23Aug26-14:07:03:482516"

# The ids line boxes the agent id and parent agent id down to their last four
# characters, so these are what AGENT_ID and PARENT_AGENT_ID above actually
# print as. The session id prints in full, unchanged from SESSION_ID above.
AGENT_ID_SHORT = "t-42"
PARENT_AGENT_ID_SHORT = "nt-1"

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
LIGHT_BLUE = "\033[38;5;117m"
INDENT = "    "
SEPARATOR = DARK_BROWN + " | " + RESET
# Between the two halves of one field: an id and its name, or a model and its
# effort. Three of these on a line now, against three separators between the
# four fields.
PAIR_SEPARATOR = DARK_BROWN + "/" + RESET
ARROW = DARK_BROWN + " -> " + RESET
# The short forms are spelled out here rather than imported, for the same
# reason the palette is: a changed rendering should fail a test, not slip past
# one. UNKNOWN_MODEL and friends are still the values a row stores; these are
# only what log_format prints in their place. The agent-id-shaped ones are
# boxed to their last four characters; the session id prints in full.
MISSING_SESSION_ID = RED + "noSession" + RESET
MISSING_AGENT_ID = RED + "gent" + RESET
MISSING_PARENT_AGENT_ID = GRAY + "null" + RESET
MAIN_AGENT_ID_SHORT = "agt0"
UNRESOLVED_PARENT_AGENT_ID = RED + "rent" + RESET
CLAIM_NOT_FOUND_SHORT = RED + "atch" + RESET
CLAIM_CONTRADICTED_SHORT = RED + "cted" + RESET
MISSING_MODEL = GRAY + "null" + RESET
MISSING_EFFORT = GRAY + "null" + RESET
MISSING_SESSION_NAME = GRAY + "null" + RESET
MISSING_AGENT_NAME = GRAY + "null" + RESET
UNOBSERVED_MODEL = RED + "nullModel" + RESET
UNOBSERVED_EFFORT = RED + "nullEffort" + RESET
UNOBSERVED_SESSION_NAME = RED + "unnamed" + RESET
UNOBSERVED_AGENT_NAME = RED + "unnamed" + RESET
SHORT_INFO_TAG = "I"
CONTEXT_TOKENS = 128_400


def entry(message="Some message", session_id=SESSION_ID,
          session_name=SESSION_NAME, agent_id=AGENT_ID, agent_name=AGENT_NAME,
          parent_agent_id=PARENT_AGENT_ID, model=MODEL, effort=EFFORT,
          tag="INFO", title=None, subtitle=None, logged_at=LOGGED_AT, id=1,
          context_tokens=CONTEXT_TOKENS):
    # context_tokens is on the row and on no line: the log narrates a session
    # and a context size is a measurement of one, which the session panel
    # draws. It is passed here so an Entry is a whole row.
    return Entry(id=id, logged_at=logged_at, session_id=session_id,
                 session_name=session_name, agent_id=agent_id,
                 agent_name=agent_name, parent_agent_id=parent_agent_id,
                 model=model, effort=effort, tag=tag, message=message,
                 title=title, subtitle=subtitle,
                 context_tokens=context_tokens)


def ids_line(session_id=SESSION_ID, session_name=SESSION_NAME,
             agent_id=AGENT_ID_SHORT, agent_name=AGENT_NAME,
             parent_agent_id=PARENT_AGENT_ID_SHORT, model=MODEL, effort=EFFORT):
    """The full id line: agent, session, parent, model — each with its pair."""
    return "{}{}{}{}{}{}{}{}{}{}{}{}{}".format(
        agent_id, PAIR_SEPARATOR, agent_name, SEPARATOR,
        session_id, PAIR_SEPARATOR, session_name, SEPARATOR,
        parent_agent_id, SEPARATOR,
        model, PAIR_SEPARATOR, effort)


def tag_message_line(message, tag=SHORT_INFO_TAG):
    """The tag as it prints, which for the default INFO tag is "I"."""
    return "{}{}{}".format(tag, ARROW, message)


def root_row(**fields):
    """A row of the main thread's, which is what an unindented row is.

    Every test below that is about a title's colour or a block's layout wants a
    row drawn flush left, and flush left is read off the agent id rather than
    off a NULL parent — see agent_lineage.depth_of and
    notes/features/agentIds/adrs/nullParentReadsAsUnplaced.md. Passing only
    parent_agent_id=None used to be enough, and drew a subagent row like the
    main thread's.
    """
    return entry(agent_id=MAIN_AGENT_ID, parent_agent_id=None, **fields)


def root_ids_line(**fields):
    """The ids line such a row prints: the main agent's id, and no parent."""
    return ids_line(agent_id=MAIN_AGENT_ID_SHORT,
                    parent_agent_id=MISSING_PARENT_AGENT_ID, **fields)


def G_a_row_has_no_title_and_no_subtitle_W_it_is_formatted_T_it_prints_time_ids_then_tag_and_message():
    # given a root row, so indentation stays out of a test that is about line
    # shape rather than depth
    row = root_row(message="Some message")

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines == [
        LOGGED_AT_PRETTY,
        root_ids_line(),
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
    assert line.startswith(AGENT_ID_SHORT + PAIR_SEPARATOR)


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


def G_the_parent_agent_id_is_the_main_agent_marker_W_the_ids_line_is_formatted_T_it_prints_as_agt0():
    # given the marker log_store uses for "this agent's parent is the main
    # agent" — a value with no real generated tail, unlike a normal agent id
    row = entry(parent_agent_id=MAIN_AGENT_ID)

    # when
    line = log_format.format_ids(row)

    # then
    assert line == ids_line(parent_agent_id=MAIN_AGENT_ID_SHORT)


def G_the_agent_id_is_the_main_agent_marker_W_the_ids_line_is_formatted_T_it_prints_as_agt0():
    # given the main agent's own row, whose agent_id is the same marker used
    # elsewhere for "this agent's parent is the main agent" — it has no real
    # generated tail either, so it gets the same fixed short form
    row = entry(agent_id=MAIN_AGENT_ID)

    # when
    line = log_format.format_ids(row)

    # then
    assert line == ids_line(agent_id=MAIN_AGENT_ID_SHORT)


def G_an_agent_or_parent_id_is_longer_than_four_characters_W_the_ids_line_is_formatted_T_only_the_last_four_print():
    # given
    row = entry(agent_id="abcdefgh", session_id="ijklmnop",
                parent_agent_id="qrstuvwx")

    # when
    line = log_format.format_ids(row)

    # then the session id is unboxed, so it prints in full
    assert line == ids_line(agent_id="efgh", session_id="ijklmnop",
                            parent_agent_id="uvwx")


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
    assert CLAIM_NOT_FOUND_SHORT in not_found_line
    assert CLAIM_CONTRADICTED_SHORT in contradicted_line


def G_an_unresolved_and_an_absent_parent_W_both_are_formatted_T_the_unknown_marker_is_red_and_the_absent_parent_grey():
    # given
    unresolved = entry(parent_agent_id=UNKNOWN_PARENT_AGENT_ID)
    absent = entry(parent_agent_id=None)

    # when
    unresolved_line = log_format.format_ids(unresolved)
    absent_line = log_format.format_ids(absent)

    # then
    assert "\033[38;5;9mrent\033[0m" in unresolved_line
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
    assert "\033[38;5;9mnullModel\033[0m" in unobserved_line
    assert "\033[38;5;9mnullEffort\033[0m" in unobserved_line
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
    assert "\033[38;5;9mnoSession\033[0m" in line
    assert "\033[38;5;9mgent\033[0m" in line
    assert "\033[38;5;244mnull\033[0m" in line


def G_an_ids_line_is_formatted_W_the_line_is_read_T_all_separators_are_dark_brown():
    # given
    row = entry()

    # when
    line = log_format.format_ids(row)

    # then
    assert line.count("\033[38;5;94m | \033[0m") == 3
    assert line.count("\033[38;5;94m/\033[0m") == 3


def G_every_id_is_present_W_the_ids_line_is_formatted_T_the_ids_stay_uncoloured():
    # given
    row = entry()

    # when
    line = log_format.format_ids(row)

    # then
    uncoloured = line.replace(SEPARATOR, " | ").replace(
        PAIR_SEPARATOR, "/")
    assert "\033[" not in uncoloured
    assert uncoloured == (
        "t-42/general-purpose | session-7/Naming the columns | nt-1"
        " | claude-sonnet-5/xhigh")


def G_a_row_has_a_title_with_no_colour_W_it_is_formatted_T_the_time_and_title_share_one_line():
    # given a root row, so indentation stays out of a test that is about the
    # line shape rather than depth
    title = "My Title Yes"
    row = root_row(title=title)
    text = LOGGED_AT_PRETTY + " " + title

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines[0] == text
    assert lines[1] == root_ids_line()
    assert lines[2] == tag_message_line("Some message")


def G_a_title_this_project_gives_no_colour_W_it_is_formatted_T_the_line_stays_uncoloured():
    # given a root row, so indentation stays out of a test that is about
    # colour rather than depth
    row = root_row(title="Subagent Spawned")
    text = LOGGED_AT_PRETTY + " Subagent Spawned"

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines[0] == text


def G_a_title_has_a_colour_W_it_is_formatted_T_the_time_and_title_line_is_painted():
    # given a root row, so indentation stays out of a test that is about
    # colour rather than depth
    title = "Session Start"
    row = root_row(title=title)
    text = LOGGED_AT_PRETTY + " " + title

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines[0] == GREEN + text + RESET


def G_a_session_opening_and_a_subagent_opening_W_both_are_formatted_T_the_subagent_takes_the_darker_green():
    # given a session start at the root and a subagent start one level under it
    session = root_row(title="Session Start")
    subagent = entry(title="Subagent Start", parent_agent_id=MAIN_AGENT_ID)

    # when
    session_lines = log_format.format_entry(session)
    subagent_lines = log_format.format_entry(subagent)

    # then
    assert session_lines[0] == GREEN + LOGGED_AT_PRETTY + " Session Start" + RESET
    assert subagent_lines[0] == (
        INDENT + DARK_GREEN + LOGGED_AT_PRETTY + " Subagent Start" + RESET)


def G_work_finishing_and_a_guardrail_violation_W_both_are_formatted_T_one_is_grey_and_the_other_red():
    # given root rows, so indentation stays out of a test that is about
    # colour rather than depth
    done = root_row(title="Subagent Work Done")
    violation = root_row(title="Guardrail Violation")

    # when
    done_lines = log_format.format_entry(done)
    violation_lines = log_format.format_entry(violation)

    # then
    assert done_lines[0] == GRAY + LOGGED_AT_PRETTY + " Subagent Work Done" + RESET
    assert violation_lines[0] == RED + LOGGED_AT_PRETTY + " Guardrail Violation" + RESET


def G_a_subagent_and_the_main_agent_finishing_a_turn_W_both_are_formatted_T_both_are_grey():
    # given root rows, so indentation stays out of a test that is about
    # colour rather than depth
    subagent = root_row(title="Subagent Work Done")
    main_agent = root_row(title="Main Agent Work Done")

    # when
    subagent_lines = log_format.format_entry(subagent)
    main_agent_lines = log_format.format_entry(main_agent)

    # then
    assert subagent_lines[0] == GRAY + LOGGED_AT_PRETTY + " Subagent Work Done" + RESET
    assert main_agent_lines[0] == GRAY + LOGGED_AT_PRETTY + " Main Agent Work Done" + RESET


def G_a_skill_invocation_W_it_is_formatted_T_the_title_is_yellow():
    # given a root row, so indentation stays out of a test that is about
    # colour rather than depth
    row = root_row(title="Skill Triggered")

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines[0] == YELLOW + LOGGED_AT_PRETTY + " Skill Triggered" + RESET


def G_a_session_opening_and_the_same_session_ending_W_both_are_formatted_T_one_is_green_and_the_other_black():
    # given root rows, so indentation stays out of a test that is about
    # colour rather than depth
    start = root_row(title="Session Start")
    end = root_row(title="Session End")

    # when
    start_lines = log_format.format_entry(start)
    end_lines = log_format.format_entry(end)

    # then
    assert start_lines[0] == GREEN + LOGGED_AT_PRETTY + " Session Start" + RESET
    assert end_lines[0] == BLACK + LOGGED_AT_PRETTY + " Session End" + RESET


def G_a_row_has_a_subtitle_and_no_title_W_it_is_formatted_T_the_subtitle_sits_between_the_time_and_ids_lines():
    # given a root row, so indentation stays out of a test that is about the
    # subtitle marker rather than depth
    row = root_row(subtitle="A subtitle")

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines == [
        LOGGED_AT_PRETTY,
        "+++ A subtitle +++",
        root_ids_line(),
        tag_message_line("Some message"),
    ]


def G_a_row_has_a_title_and_a_subtitle_W_it_is_formatted_T_both_blocks_precede_the_ids_line():
    # given a root row, so indentation stays out of a test that is about
    # block ordering rather than depth
    row = root_row(title="Title", subtitle="Subtitle")
    text = LOGGED_AT_PRETTY + " Title"

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines[:2] == [text, "+++ Subtitle +++"]
    assert lines[2] == root_ids_line()
    assert lines[3] == tag_message_line("Some message")


def G_a_row_is_tagged_with_a_level_W_it_is_formatted_T_the_level_prints_as_its_first_letter():
    # given the four levels log_levels defines
    lines = [log_format.format_tag_message(entry(tag=tag))
             for tag in ("DEBUG", "INFO", "WARN", "ERROR")]

    # then
    assert lines == [tag_message_line("Some message", tag=short)
                     for short in ("D", "I", "W", "E")]


def G_a_tag_outside_the_four_levels_is_on_the_row_W_it_is_formatted_T_it_prints_as_stored():
    # given the log has held free-form tags since before the levels existed
    row = entry(tag="AUDIT")

    # when
    line = log_format.format_tag_message(row)

    # then
    assert line == tag_message_line("Some message", tag="AUDIT")


def G_a_message_longer_than_fifty_characters_W_it_is_formatted_T_it_is_cut_with_an_ellipsis():
    # given a read line, which is where an unbounded path makes this happen
    long_message = "tool=Read out=11B file_path=" + "a" * 60
    row = entry(message=long_message)

    # when
    line = log_format.format_tag_message(row)

    # then the front survives — the tool and the size — and the path is cut
    printed = line.split(ARROW)[-1]
    assert len(printed) == 50
    assert printed.startswith("tool=Read out=11B file_path=")
    assert printed.endswith("...")


def G_a_message_of_exactly_fifty_characters_W_it_is_formatted_T_it_prints_whole():
    # given
    row = entry(message="x" * 50)

    # when
    line = log_format.format_tag_message(row)

    # then
    assert line == tag_message_line("x" * 50)


def G_a_debug_row_with_a_title_this_project_gives_no_colour_W_it_is_formatted_T_the_title_is_light_blue():
    # given a file read, the one event logged at DEBUG, at the root so that
    # indentation stays out of a test about colour
    row = root_row(title="File Read", tag="DEBUG")

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines[0] == LIGHT_BLUE + LOGGED_AT_PRETTY + " File Read" + RESET


def G_a_debug_row_whose_title_has_a_colour_of_its_own_W_it_is_formatted_T_the_title_colour_wins():
    # given
    row = root_row(title="Session Start", tag="DEBUG")

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines[0] == GREEN + LOGGED_AT_PRETTY + " Session Start" + RESET


def G_an_info_row_with_an_uncoloured_title_W_it_is_formatted_T_it_stays_uncoloured():
    # given the default level, which colours nothing by itself
    row = root_row(title="Subagent Spawned", tag="INFO")

    # when
    lines = log_format.format_entry(row)

    # then
    assert lines[0] == LOGGED_AT_PRETTY + " Subagent Spawned"


def G_the_agent_id_is_the_empty_string_W_the_ids_line_is_formatted_T_it_prints_as_the_missing_id_error():
    # given - the module's own SQL filters for `agent_id <> ''`, so an empty
    # string is an absence the table holds and not a value to print. Rendered
    # as nothing it left a zero-width field with no marker, and the line after
    # it lost its alignment.
    row = entry(agent_id="")

    # when
    line = log_format.format_ids(row)

    # then
    assert line == ids_line(agent_id=MISSING_AGENT_ID)
