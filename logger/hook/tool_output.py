"""What a finished tool call handed back, flattened to one string.

`tool_response` arrives as whatever the tool answered with — a string from
some, a structure from others — and two callers need it as text: claude_hook
prints its byte count on the read's log line, and file_read estimates what it
cost when the call named no file it could measure. Both are asking how much
came back rather than what was in it, so the whole response is measured as the
JSON it arrived as rather than reached into.

They were the same three lines in two modules, which is how a byte count and a
token estimate over the same field drift apart. One module answers both.

None means the payload carried no response at all, which is what separates a
finished call from one that has not run — a PreToolUse payload has no such
field, and that absence is the thing claude_hook reads it for.
"""

import json


def text(response):
    """The response as one string, or None when the payload carried none.

    A response that will not serialise falls back to its repr rather than to
    nothing: how much came back is still answerable from that, and nothing in a
    hook may raise.
    """
    if response is None:
        return None
    if isinstance(response, str):
        return response
    try:
        return json.dumps(response)
    except Exception:
        return str(response)
