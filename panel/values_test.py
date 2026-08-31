"""Tests for panel.values: exact stored literals and marker membership."""

from panel import values


def G_v1_vocabulary_W_reading_marker_literals_T_exact_spellings_kept():
    assert values.MAIN_AGENT_ID == "---MAIN AGENT---"
    assert values.UNKNOWN_MODEL == "UNKNOWN_MODEL"
    assert values.UNKNOWN_EFFORT == "UNKNOWN_EFFORT"
    assert values.UNKNOWN_SESSION_NAME == "UNKNOWN_SESSION_NAME"
    assert values.UNKNOWN_AGENT_NAME == "UNKNOWN_AGENT_NAME"
    assert values.UNKNOWN_SKILL_NAME == "UNKNOWN_SKILL_NAME"
    assert values.UNKNOWN_PARENT_AGENT_ID == "UNKNOWN_PARENT_AGENT_ID"


def G_v1_vocabulary_W_reading_claim_markers_T_prose_sentences_kept():
    assert values.PARENT_CLAIM_NOT_FOUND == "The claim found no match"
    assert values.PARENT_CLAIM_CONTRADICTED == "The claim was contradicted"


def G_marker_tuple_W_reading_members_T_the_three_parent_markers():
    assert values.UNRESOLVED_PARENT_MARKERS == (
        "UNKNOWN_PARENT_AGENT_ID",
        "The claim found no match",
        "The claim was contradicted",
    )


def G_each_parent_marker_W_is_unresolved_parent_T_true():
    for marker in values.UNRESOLVED_PARENT_MARKERS:
        assert values.is_unresolved_parent(marker)


def G_null_parent_W_is_unresolved_parent_T_false():
    assert not values.is_unresolved_parent(None)


def G_main_agent_id_W_is_unresolved_parent_T_false():
    assert not values.is_unresolved_parent(values.MAIN_AGENT_ID)


def G_real_agent_id_W_is_unresolved_parent_T_false():
    assert not values.is_unresolved_parent("a1b2c3d4")
