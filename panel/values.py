"""The stored markers for facts nothing observed, plus the main thread's id.

A gap is named, never blanked and never guessed; NULL stays for a caller who
said nothing at all. Causes per notes/unknownLogValues.md (the authority);
names listed in notes/dataTypes.md.
"""

UNKNOWN_PARENT_AGENT_ID = "UNKNOWN_PARENT_AGENT_ID"
PARENT_CLAIM_NOT_FOUND = "The claim found no match"
PARENT_CLAIM_CONTRADICTED = "The claim was contradicted"

UNKNOWN_MODEL = "UNKNOWN_MODEL"
UNKNOWN_EFFORT = "UNKNOWN_EFFORT"

UNKNOWN_SESSION_NAME = "UNKNOWN_SESSION_NAME"
UNKNOWN_AGENT_NAME = "UNKNOWN_AGENT_NAME"
UNKNOWN_SKILL_NAME = "UNKNOWN_SKILL_NAME"

UNRESOLVED_PARENT_MARKERS = (UNKNOWN_PARENT_AGENT_ID, PARENT_CLAIM_NOT_FOUND,
                             PARENT_CLAIM_CONTRADICTED)

MAIN_AGENT_ID = "---MAIN AGENT---"


def is_unresolved_parent(parent_agent_id):
    """Whether this parent value is a marker rather than an agent's id.

    False for NULL, a genuine root, and for MAIN_AGENT_ID, a stored id
    rather than a marker.
    """
    return parent_agent_id in UNRESOLVED_PARENT_MARKERS
