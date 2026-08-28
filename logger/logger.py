"""File logger with daily rotation and optional title / subtitle blocks.

Message lines carry ANSI colour, and a title block carries whatever colour the
caller asked for — the logger publishes a small palette to name one by, and
picks none itself. The escape codes are written to the log file as well as to
stdout, so `cat` and `tail -f` on a log file show the
colours too. Tools that do not decode escapes (grep, less without -R) see the
raw sequences.

Writing to the file is the point; echoing to stdout is a convenience for a
caller run by hand. A caller whose stdout is read by something else — a Claude
Code hook, whose stdout is fed back into the model's context — passes
echo=False and gets the file write alone.
"""

import configparser
import os

import time_utils

_CONFIG_SECTION = "logs"
_DEFAULT_CONFIG_FILE = "logs.config"
_LINEAGE_ROOT_KEY = "lineage_root_path"
_DEFAULT_LINEAGE_ROOT = "./lineage"

# Set by a test that drives the hook as a real subprocess: it cannot pass
# arguments in, and it must not write into the roots a live session uses.
_LOGS_ROOT_ENV = "CLAUDE_HARNESS_LOGS_ROOT"
_LINEAGE_ROOT_ENV = "CLAUDE_HARNESS_LINEAGE_ROOT"

_LOG_EXTENSION = ".log"
_SUBTITLE_PREFIX = "+++ "
_SUBTITLE_SUFFIX = " +++"
_FIELD_SEPARATOR = " | "
_MESSAGE_SEPARATOR = " -> "
_MISSING_SESSION_ID = "ERROR_MISSING_SESSION_ID"
_MISSING_AGENT_ID = "ERROR_MISSING_AGENT_ID"
_MISSING_PARENT_AGENT_ID = "null"

# A parent that should exist but could not be worked out, as opposed to a root
# agent that has none. Public, because callers pass it in as parentAgentId
# rather than inventing their own marker.
UNKNOWN_PARENT_AGENT_ID = "UNKNOWN_PARENT_AGENT_ID"

# 256 colour codes: 9 is the terminal theme's bright red, 244 a mid grey that
# stays readable on light and dark backgrounds, 94 a dark brown.
_ANSI_RESET = "\033[0m"
_ANSI_RED = "\033[38;5;9m"
_ANSI_GRAY = "\033[38;5;244m"
_ANSI_DARK_BROWN = "\033[38;5;94m"

# The palette a caller may paint a title with. Public, because which colour a
# title takes is the caller's decision — the logger knows nothing about the
# events it is titling — and naming a colour beats passing an escape code in.
# 10 is the theme's bright green, 28 a green dark enough to read as a step down
# from it, 16 a true black, and grey and red are the same 244 and 9 the missing
# id markers use.
GREEN = "\033[38;5;10m"
DARK_GREEN = "\033[38;5;28m"
BLACK = "\033[38;5;16m"
GRAY = _ANSI_GRAY
RED = _ANSI_RED


def paint(text, color):
    """Wrap text in an ANSI colour, closing it again with a reset."""
    return "{}{}{}".format(color, text, _ANSI_RESET)


class LogsConfig:
    """Reads logs.config and resolves the full path of the log file.

    Relative paths in the config are resolved against the directory holding
    logs.config, so behaviour does not depend on the caller's cwd.

    file_name_override skips the daily date suffix and is used by the tests,
    which need a file named exactly <name>_test_<ddMMMYYhhmmss>.log.

    There are two roots. logs_root_path holds the log files; lineage_root_path
    holds the per session record of which agent spawned which, which the hook
    keeps so a line can name a parent agent. Each can be overridden by argument
    or, for a hook running as a subprocess that cannot be passed one, by an
    environment variable.
    """

    def __init__(self, config_path=None, file_name_override=None,
                 root_path_override=None, lineage_root_override=None):
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.config_path = config_path or os.path.join(
            self.base_dir, _DEFAULT_CONFIG_FILE)

        parser = configparser.ConfigParser()
        if not parser.read(self.config_path):
            raise FileNotFoundError(
                "Could not read config file: {}".format(self.config_path))
        section = parser[_CONFIG_SECTION]

        self.default_log_file_name = section["default_log_file_name"]
        self.default_log_tag = section["default_log_tag"]
        self.logs_root_path = self._resolve(
            root_path_override
            or os.environ.get(_LOGS_ROOT_ENV)
            or section["logs_root_path"])
        self.lineage_root_path = self._resolve(
            lineage_root_override
            or os.environ.get(_LINEAGE_ROOT_ENV)
            or section.get(_LINEAGE_ROOT_KEY, _DEFAULT_LINEAGE_ROOT))

        if file_name_override:
            name = file_name_override
        else:
            name = "{}_{}".format(self.default_log_file_name,
                                  time_utils.current_date_pretty())
        self.file_name = os.path.join(
            self.logs_root_path, name + _LOG_EXTENSION)

    def _resolve(self, path):
        if os.path.isabs(path):
            return path
        return os.path.normpath(os.path.join(self.base_dir, path))


class Logger:
    """Writes log lines to the file, and by default echoes them to stdout.

    echo=False keeps stdout empty. A caller whose stdout is consumed rather
    than read by a person needs that: Claude Code feeds a hook's stdout into
    the model's context, where a log line is noise that costs tokens at every
    session start.
    """

    def __init__(self, config: LogsConfig, echo=True):
        self.filename = config.file_name
        self.default_tag = config.default_log_tag
        self.time_utils = time_utils
        self.echo = echo

    def create_log_message(self, message, tag, sessionId=None, agentId=None,
                           parentAgentId=None):
        """<time> | <session id> | <agent id> | <parent agent id>: <tag> -> <msg>.

        sessionId and agentId are mandatory, so a missing one is written in red
        as ERROR_MISSING_SESSION_ID or ERROR_MISSING_AGENT_ID. parentAgentId is
        optional, because a root agent has no parent, and a missing one is
        written as a grey "null". A parent that should exist but could not be
        resolved arrives as UNKNOWN_PARENT_AGENT_ID and is written in red, so
        that gap never reads as a root. The separators are dark brown; ids that
        are present, the time and the tag keep the terminal's own colour.
        """
        time = self.time_utils.current_time_pretty()
        session = (paint(_MISSING_SESSION_ID, _ANSI_RED) if sessionId is None
                   else sessionId)
        agent = (paint(_MISSING_AGENT_ID, _ANSI_RED) if agentId is None
                 else agentId)
        if parentAgentId is None:
            parent = paint(_MISSING_PARENT_AGENT_ID, _ANSI_GRAY)
        elif parentAgentId == UNKNOWN_PARENT_AGENT_ID:
            parent = paint(UNKNOWN_PARENT_AGENT_ID, _ANSI_RED)
        else:
            parent = parentAgentId
        separator = paint(_FIELD_SEPARATOR, _ANSI_DARK_BROWN)
        arrow = paint(_MESSAGE_SEPARATOR, _ANSI_DARK_BROWN)
        return "{}{}{}{}{}{}{}: {}{}{}".format(
            time, separator, session, separator, agent, separator, parent,
            tag, arrow, message)

    def create_title_lines(self, title, color=None):
        """Blank line, dashes, the title, dashes. Dashes match the title.

        A colour paints the title and both rules of dashes, so the whole block
        reads as one. The dashes are measured before painting, so an escape
        code never widens them. color=None leaves the block in the terminal's
        own colour, which is what a caller with no palette of its own gets.
        """
        dashes = "-" * len(title)
        if color is None:
            return ["", dashes, title, dashes]
        return ["", paint(dashes, color), paint(title, color),
                paint(dashes, color)]

    def create_subtitle_line(self, subtitle):
        return "{}{}{}".format(_SUBTITLE_PREFIX, subtitle, _SUBTITLE_SUFFIX)

    def log(self, message, sessionId=None, agentId=None, parentAgentId=None,
            tag=None, title=None, subtitle=None, titleColor=None):
        if tag is None:
            tag = self.default_tag

        lines = []
        if title is not None:
            lines.extend(self.create_title_lines(title, titleColor))
        if subtitle is not None:
            lines.append(self.create_subtitle_line(subtitle))
        lines.append(self.create_log_message(message, tag, sessionId, agentId,
                                             parentAgentId))

        os.makedirs(os.path.dirname(self.filename), exist_ok=True)
        with open(self.filename, "a") as f:
            for line in lines:
                if self.echo:
                    print(line)
                f.write(line + "\n")
