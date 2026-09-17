"""OSC 8: the escape that makes a run of terminal text clickable.

Three details make it actually work, and each was got wrong once —
`id=` carries the full agent id so a link redrawn every second keeps
highlighting as one run, the link is closed explicitly because an SGR reset
does not close it, and both sequences end with ST rather than BEL. An id
reaches this from argv, so only what cannot end or split the escape is written
into it; notes/features/telemetry/adrs/truncatedIdLinks.md.
"""

import pathlib
import string
import urllib.parse

_ID_CHARACTERS = frozenset(string.ascii_letters + string.digits + "-_")

AUTO, ALWAYS, NEVER = "auto", "always", "never"
CHOICES = (AUTO, ALWAYS, NEVER)

_START = "\033]8;id={link_id};{uri}\033\\"
_END = "\033]8;;\033\\"


def wrap(text, uri, link_id):
    """`text` as a link to `uri`, opened with a stable id and closed again.

    Whatever `text` already carries rides inside the link: colour goes within
    the hyperlink and never around it, or the escapes land between the colour
    and the glyphs it was meant for.
    """
    return _START.format(link_id=_safe_id(link_id), uri=uri) + text + _END


def _safe_id(link_id):
    """The id without whatever a terminal reads as the escape's own syntax:
    `;` and `:` split its parameters and a control character ends it."""
    return "".join(character for character in link_id
                   if character in _ID_CHARACTERS)


def uri_for(path, anchor):
    """The `file://` URI of one agent's section of the page at `path`, the
    fragment percent-encoded so the whole URI stays printable ASCII."""
    return "{}#{}".format(pathlib.Path(path).resolve().as_uri(),
                          urllib.parse.quote(anchor, safe=""))


def wanted(choice, is_a_terminal):
    """Whether to write links at all, following `ls --hyperlink`: no terminal
    can be asked whether it understands OSC 8, so `auto` guesses from the
    output being a screen and the other two settle it outright."""
    if choice == ALWAYS:
        return True
    if choice == NEVER:
        return False
    return is_a_terminal
