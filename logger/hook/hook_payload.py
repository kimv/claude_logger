"""The dict Claude Code writes to a hook's stdin, named once and read safely.

Every hook in this project is handed the same shape and each one used to spell
it out again: `session_id` was a private constant in six modules, `tool_input`
in four, and the guard that turns a missing or malformed `tool_input` into an
empty dict was written four times over. None of those spellings could be
checked against the others, so a field renamed upstream would have been found
one module at a time, by the hook that broke.

This is untrusted input from another process, which is why nothing here raises.
A payload that is not a dict reads as an empty one, a nested field that is not
the shape it should be reads as absent, and every accessor answers None or an
empty dict rather than throwing. A hook that dies takes a turn of the session
with it, so a malformed payload must cost the fields it malformed and nothing
more. See [[dataTypes]].

Two levels are named here and no more. The top level is what Claude Code
documents; `tool_input` and `tool_response` are the tool's own shapes, and the
handful of their fields this project reads are named because reaching into them
by hand is where the guard was being rewritten. Anything deeper belongs to the
module that understands it — a transcript record, a lineage record — and is not
this module's vocabulary.

Wrapping is idempotent, so a function handed one can hand it on without
knowing whether its caller had already wrapped.
"""

_EVENT_NAME = "hook_event_name"
_SESSION_ID = "session_id"
_SESSION_TITLE = "session_title"
_AGENT_ID = "agent_id"
_AGENT_TYPE = "agent_type"
_TRANSCRIPT_PATH = "transcript_path"
_CWD = "cwd"
_PROMPT = "prompt"

_TOOL_NAME = "tool_name"
_TOOL_USE_ID = "tool_use_id"
_TOOL_INPUT = "tool_input"
_TOOL_RESPONSE = "tool_response"

_COMMAND = "command"
_SKILL = "skill"
_SUBAGENT_TYPE = "subagent_type"
_MODEL = "model"
_NAME = "name"
_OFFSET = "offset"
_LIMIT = "limit"

_CHILD_AGENT_ID = "agentId"
_RESOLVED_MODEL = "resolvedModel"

_EFFORT = "effort"
_EFFORT_LEVEL = "level"


class HookPayload:
    """One hook event as Claude Code wrote it."""

    def __init__(self, payload):
        """Whatever arrived, as a dict — an empty one when it is not one."""
        if isinstance(payload, HookPayload):
            payload = payload.fields
        self.fields = payload if isinstance(payload, dict) else {}

    @property
    def event_name(self):
        """Which hook fired, which is the one field every payload carries."""
        return self.fields.get(_EVENT_NAME)

    @property
    def session_id(self):
        return self.fields.get(_SESSION_ID)

    @property
    def session_title(self):
        """A title set by hand, on the two events that carry the field."""
        return self.fields.get(_SESSION_TITLE)

    @property
    def agent_id(self):
        """The subagent the hook fired inside; absent on the main thread."""
        return self.fields.get(_AGENT_ID)

    @property
    def agent_type(self):
        return self.fields.get(_AGENT_TYPE)

    @property
    def transcript_path(self):
        return self.fields.get(_TRANSCRIPT_PATH)

    @property
    def cwd(self):
        """The directory the call ran in, which a relative path resolves against."""
        return self.fields.get(_CWD)

    @property
    def prompt(self):
        """What was typed, on UserPromptSubmit and nowhere else."""
        return self.fields.get(_PROMPT)

    @property
    def tool_name(self):
        return self.fields.get(_TOOL_NAME)

    @property
    def tool_use_id(self):
        """What ties a PreToolUse to the PostToolUse that answers it."""
        return self.fields.get(_TOOL_USE_ID)

    @property
    def tool_input(self):
        """The tool's arguments, or an empty dict when it carries none."""
        return _nested(self.fields, _TOOL_INPUT)

    @property
    def tool_response(self):
        """What the tool handed back, exactly as it arrived, or None.

        Not coerced to a dict the way `tool_input` is: some tools answer with a
        string and some with a structure, and a caller measuring how much came
        back must see the difference. The two fields of it this project reads
        are named below and do the coercing themselves.
        """
        return self.fields.get(_TOOL_RESPONSE)

    @property
    def command(self):
        """The shell line a Bash call ran."""
        return self.tool_input.get(_COMMAND)

    @property
    def skill_name(self):
        """The skill a `Skill` call invoked."""
        return self.tool_input.get(_SKILL)

    @property
    def subagent_type(self):
        """The agent type an `Agent` call asked for."""
        return self.tool_input.get(_SUBAGENT_TYPE)

    @property
    def requested_model(self):
        """The model an `Agent` call asked for, which is often none."""
        return self.tool_input.get(_MODEL)

    @property
    def agent_name(self):
        """The name an `Agent` call gave its child, which is usually none."""
        return self.tool_input.get(_NAME)

    @property
    def offset(self):
        """The first line a Read call wants."""
        return self.tool_input.get(_OFFSET)

    @property
    def limit(self):
        """How many lines a Read call wants."""
        return self.tool_input.get(_LIMIT)

    @property
    def child_agent_id(self):
        """The id the Agent tool hands back for the child it started."""
        return _nested(self.fields, _TOOL_RESPONSE).get(_CHILD_AGENT_ID)

    @property
    def resolved_model(self):
        """The full model id the Agent tool settled on for that child."""
        return _nested(self.fields, _TOOL_RESPONSE).get(_RESOLVED_MODEL)

    @property
    def effort_level(self):
        """What the firing agent is running at, when the event says at all."""
        return _nested(self.fields, _EFFORT).get(_EFFORT_LEVEL)


def _nested(fields, key):
    """One of the payload's own dicts, or an empty one when it is not a dict."""
    value = fields.get(key)
    return value if isinstance(value, dict) else {}
