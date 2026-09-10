"""How much of what a finished tool call handed back reached the context.

Callers want the size of what was read, and the response is not that: the JSON
it arrives as counts its own syntax, its escaping and keys that were never
shown, while a Read's slice arrives without the line numbers the model is
given and an output past Claude Code's cap arrives in full where only a short
preview stood in for it. So each shape is counted as what the model saw of it,
and only an unrecognised one falls back to its JSON. None means the payload
carried no response at all.
"""

import json

_FILE = "file"
_CONTENT = "content"
_START_LINE = "startLine"
_STREAMS = ("stdout", "stderr")
_PERSISTED_PATH = "persistedOutputPath"

_PREVIEW_CHARS = 2000
_PERSISTED_WRAPPER_CHARS = 116


def chars(response):
    """The characters one response put into the context, or None for none.

    A file that came back as something other than text — an image — is left
    unmeasured rather than counted as its encoding, which is an order of
    magnitude more than the model was charged for it. A response that will not
    serialise is measured as its repr rather than left unmeasured: how much
    came back is still answerable from that, and nothing in a hook may raise.
    """
    if response is None:
        return None
    if isinstance(response, str):
        return len(response)
    if is_file_content(response):
        return _numbered_chars(response[_FILE])
    counted = _counted(response)
    if counted is not None:
        return counted
    try:
        return len(json.dumps(response))
    except Exception:
        return len(str(response))


def is_file_content(response):
    """Whether what came back was a file's own content rather than output.

    The Read tool is the only one that nests its text under `file`, which is
    what makes the distinction answerable from the shape alone.
    """
    return isinstance(response, dict) and isinstance(
        response.get(_FILE), dict)


def _counted(response):
    """What a recognised response shape put into the context, else None."""
    if not isinstance(response, dict):
        return None
    if response.get(_PERSISTED_PATH):
        return _persisted_chars(response)
    if any(stream in response for stream in _STREAMS):
        return _printed_chars(response)
    body = response.get(_CONTENT)
    return len(body) if isinstance(body, str) else None


def _numbered_chars(block):
    """A Read's slice as the model was shown it, every line behind its number.

    The response carries the slice raw; what reached the context has a line
    number and a tab in front of each line, about seven per cent more. The
    numbers are absolute, so they are counted from the slice's first line
    rather than from one.
    """
    body = block.get(_CONTENT)
    if not isinstance(body, str):
        return None
    first = block.get(_START_LINE)
    first = first if isinstance(first, int) and first > 0 else 1
    return len(body) + sum(len(str(first + index)) + 1
                           for index in range(body.count("\n") + 1))


def _persisted_chars(response):
    """A persisted output as the preview that stood in for it.

    Claude Code saves an output past its cap to a file and shows the model a
    couple of kilobytes naming that file, so the streams on the response —
    held at the cap — are an order of magnitude more than was ever read.
    """
    return (min(_printed_chars(response), _PREVIEW_CHARS)
            + _PERSISTED_WRAPPER_CHARS
            + len(response.get(_PERSISTED_PATH) or ""))


def _printed_chars(response):
    """Both streams a shell command wrote, which is what a terminal shows."""
    return sum(len(value) for value in
               (response.get(stream) for stream in _STREAMS)
               if isinstance(value, str))
