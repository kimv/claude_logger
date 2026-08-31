"""Tests for panel.hook.effort: precedence, and silence vs absence."""

from panel.hook import effort
from panel.hook import lineage_record
from panel.hook.payload import HookPayload


def _event(name, level=None):
    fields = {"hook_event_name": name}
    if level is not None:
        fields["effort"] = {"level": level}
    return HookPayload(fields)


def G_payload_effort_W_settled_T_payload_beats_record():
    event = _event("PreToolUse", level="xhigh")
    assert effort.settled(event, "low") == "xhigh"


def G_no_payload_effort_W_settled_T_record_wins():
    assert effort.settled(_event("Stop"), "medium") == "medium"


def G_nothing_said_W_settled_on_bearing_event_T_no_effort():
    assert effort.settled(_event("Stop"), None) == lineage_record.NO_EFFORT


def G_nothing_said_W_settled_on_silent_event_T_none():
    assert effort.settled(_event("SessionStart"), None) is None


def G_each_bearing_event_W_observed_T_absence_reads_no_effort():
    for name in ("PreToolUse", "PostToolUse", "Stop", "SubagentStop"):
        assert effort.observed(_event(name)) == lineage_record.NO_EFFORT


def G_silent_events_W_observed_T_none():
    for name in ("SessionStart", "SubagentStart", "UserPromptSubmit", None):
        assert effort.observed(_event(name)) is None


def G_payload_effort_W_observed_T_level_returned():
    assert effort.observed(_event("SessionStart", level="high")) == "high"
