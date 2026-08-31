"""What a finished tool call handed back, flattened to one string.

Callers ask how much came back rather than what was in it, so the response is
measured as the JSON it arrived as rather than reached into. None means the
payload carried no response at all.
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
