"""File logger with daily rotation and optional title / subtitle blocks."""

import configparser
import os

import time_utils

_CONFIG_SECTION = "logs"
_DEFAULT_CONFIG_FILE = "logs.config"
_LOG_EXTENSION = ".log"
_SUBTITLE_PREFIX = "+++ "
_SUBTITLE_SUFFIX = " +++"
_MISSING_AGENT_ID = "ERROR_MISSING_AGENT_ID"
_MISSING_PARENT_AGENT_ID = "null"


class LogsConfig:
    """Reads logs.config and resolves the full path of the log file.

    Relative paths in the config are resolved against the directory holding
    logs.config, so behaviour does not depend on the caller's cwd.

    file_name_override skips the daily date suffix and is used by the tests,
    which need a file named exactly <name>_test_<ddMMMYYhhmmss>.log.
    """

    def __init__(self, config_path=None, file_name_override=None,
                 root_path_override=None):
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
            root_path_override or section["logs_root_path"])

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
    def __init__(self, config: LogsConfig):
        self.filename = config.file_name
        self.default_tag = config.default_log_tag
        self.time_utils = time_utils

    def create_log_message(self, message, tag, agentId=None,
                           parentAgentId=None):
        """<time> | <agent id> | <parent agent id>: <tag> -> <message>.

        agentId is mandatory, so a missing one is written as
        ERROR_MISSING_AGENT_ID instead of an id. parentAgentId is optional,
        because a root agent has no parent, and is written as "null".
        """
        time = self.time_utils.current_time_pretty()
        agent = _MISSING_AGENT_ID if agentId is None else agentId
        parent = (_MISSING_PARENT_AGENT_ID if parentAgentId is None
                  else parentAgentId)
        return "{} | {} | {}: {} -> {}".format(
            time, agent, parent, tag, message)

    def create_title_lines(self, title):
        """Blank line, dashes, the title, dashes. Dashes match the title."""
        dashes = "-" * len(title)
        return ["", dashes, title, dashes]

    def create_subtitle_line(self, subtitle):
        return "{}{}{}".format(_SUBTITLE_PREFIX, subtitle, _SUBTITLE_SUFFIX)

    def log_current_time(self, agentId=None, parentAgentId=None):
        self.log(f"Current time = {self.time_utils.current_time_pretty()}",
                 agentId=agentId, parentAgentId=parentAgentId)

    def log(self, message, agentId=None, parentAgentId=None, tag=None,
            title=None, subtitle=None):
        if tag is None:
            tag = self.default_tag

        lines = []
        if title is not None:
            lines.extend(self.create_title_lines(title))
        if subtitle is not None:
            lines.append(self.create_subtitle_line(subtitle))
        lines.append(self.create_log_message(message, tag, agentId,
                                             parentAgentId))

        os.makedirs(os.path.dirname(self.filename), exist_ok=True)
        with open(self.filename, "a") as f:
            for line in lines:
                print(line)
                f.write(line + "\n")
