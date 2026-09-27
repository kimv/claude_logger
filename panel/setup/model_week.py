"""The model week as the setup turns it on and off and reports it: the opt-in
that lets the status line read Claude Code's OAuth token and ask Anthropic's
usage endpoint; per notes/features/telemetry/adrs/modelWeekOptIn.md."""

from panel import options
from panel.hook import usage_endpoint

FLAG = "--model-week"
ON = "on"
OFF = "off"
CHOICES = (ON, OFF)

_ON = ("model week: on. The status line reads Claude Code's OAuth token and "
       "sends it to Anthropic, at {url}, at most once a minute. That fills "
       "the usage row's Fable slot.")
_OFF = ("model week: off. Claude Code's OAuth token is not read and nothing "
        "is sent. The usage row's Fable slot stays empty.")
_HOW = ("  {flag} on   fills that slot: the status line then reads Claude "
        "Code's OAuth token and sends it to Anthropic, at {url}, which "
        "Anthropic does not document, at most once a minute")


def turn(choice):
    """Turns the model week on when `choice` is ON and off for anything else,
    as the line that reports it."""
    options.turn(options.MODEL_WEEK, choice == ON)
    return [_state()]


def report():
    """Whether the model week is on, as the line saying so, and under it how
    it is turned on while it is off."""
    if options.is_on(options.MODEL_WEEK):
        return [_state()]
    return [_state(), _HOW.format(flag=FLAG, url=usage_endpoint.URL)]


def forget():
    """Turns the model week off where it was on, as the line that reports it;
    no line where it was off already."""
    if not options.is_on(options.MODEL_WEEK):
        return []
    return turn(OFF)


def _state():
    """The line saying whether the model week is on, and what that means."""
    sentence = _ON if options.is_on(options.MODEL_WEEK) else _OFF
    return sentence.format(url=usage_endpoint.URL)
