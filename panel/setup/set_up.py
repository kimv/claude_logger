"""Entry point for the `/claude-panel:setup` skill: what a plugin cannot ship
for itself — the status line that feeds the usage row, and a `claude-panel`
command — put in place, or taken out again with `--remove`; and the model
week turned on or off with `--model-week`.

Every line printed is for the skill to relay; per
notes/features/telemetry/adrs/setupKeepsStatusLine.md.
"""

import argparse
import os
import sys

_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from panel import config, launcher
from panel.hook import launcher_install
from panel.setup import (command_link, model_week, settings_file,
                         status_line_setting)

BACKUP_DIR = "backups"

_STATUS_LINE = {
    status_line_setting.REGISTERED:
        "status line: registered. It feeds the panel's usage row.",
    status_line_setting.KEPT:
        "status line: registered. Yours keeps showing, run by the panel's: "
        "{command}",
    status_line_setting.ALREADY:
        "status line: already feeds the panel. Nothing changed.",
    status_line_setting.SKIPPED:
        "status line: left alone, as asked. The panel's usage row stays "
        "empty.",
    status_line_setting.NEEDS_A_CHOICE:
        "status line: NEEDS A CHOICE. Another one is registered: {command}\n"
        "  --status-line keep   registers the panel's, which runs yours and "
        "shows what it prints\n"
        "  --status-line skip   leaves yours alone, and the panel's usage "
        "row stays empty",
    status_line_setting.RESTORED:
        "status line: yours is back, as it was before the panel's.",
    status_line_setting.REMOVED: "status line: the panel's is removed.",
    status_line_setting.NOT_THE_PANELS:
        "status line: not the panel's. Left alone.",
}
_BACKUP = "settings: {path} rewritten, what it held copied to {backup}"
_NEW_FILE = "settings: {path} written, there was none before"

_LINKED = "command: claude-panel, linked at {link}"
_NOT_LINKED = {
    command_link.NOT_ON_PATH:
        "command: not linked, {directory} is not on the PATH.",
    command_link.TAKEN:
        "command: not linked, {link} is already something else.",
}
_UNLINKED = "command: {link} removed."
_START = "start the panel with: {command}"
_BY_PATH = "python3 {}"
_DATA = "data: kept in {folder}. Delete that folder to remove it."

_NO_LAUNCHER = "{} could not be written"
_FAILED = "claude-panel setup failed, and changed nothing further: {}"


def set_up(choice=None):
    """The launcher, the status line and the command put in place, as the
    lines that report it and say whether the model week is on."""
    launcher_install.install()
    panel = os.path.join(config.home_path(), launcher.PANEL)
    if not os.path.isfile(panel):
        raise OSError(_NO_LAUNCHER.format(panel))
    registered = _status_line(
        lambda settings, folder: status_line_setting.set_up(
            settings, folder, choice))
    return registered + model_week.report() + _link(panel)


def remove():
    """The status line and the command taken out again and the model week
    turned off, the data left, as the lines that report it."""
    folder = config.home_path()
    lines = _status_line(status_line_setting.remove)
    status_line_setting.forget(folder)
    lines.extend(model_week.forget())
    link = command_link.path()
    if command_link.unlink(os.path.join(folder, launcher.PANEL)):
        lines.append(_UNLINKED.format(link=link))
    return lines + [_DATA.format(folder=folder)]


def _status_line(change):
    """The settings read, `change` made to them, and written back behind a
    copy when it changed them, as the lines that report it."""
    folder = config.home_path()
    path = settings_file.path()
    settings = settings_file.read(path)
    before = status_line_setting.command_of(
        settings.get(status_line_setting.KEY))
    outcome = change(settings, folder)
    lines = [_STATUS_LINE[outcome].format(command=before)]
    if outcome in status_line_setting.CHANGES:
        backup = settings_file.write(
            path, settings, os.path.join(folder, BACKUP_DIR))
        lines.append((_BACKUP if backup else _NEW_FILE).format(
            path=path, backup=backup))
    return lines


def _link(panel):
    """The command linked to the launcher at `panel`, as the lines saying
    whether it was and how the panel is started."""
    outcome = command_link.link(panel)
    link = command_link.path()
    if outcome == command_link.LINKED:
        return [_LINKED.format(link=link),
                _START.format(command=command_link.NAME)]
    return [_NOT_LINKED[outcome].format(
                link=link, directory=os.path.dirname(link)),
            _START.format(command=_BY_PATH.format(panel))]


def _parser():
    parser = argparse.ArgumentParser(
        description="Finish installing the claude-panel plugin: register the "
                    "status line that feeds the panel's usage row and link "
                    "the claude-panel command. With --remove or --model-week "
                    "it does that one thing instead.")
    parser.add_argument(
        "--status-line", choices=status_line_setting.CHOICES,
        help="what to do when another status line is registered already: "
             "`keep` registers the panel's, which runs the other and shows "
             "what it prints; `skip` leaves the other alone")
    instead = parser.add_mutually_exclusive_group()
    instead.add_argument(
        "--remove", action="store_true",
        help="take the status line and the command out again, putting back "
             "the status line that was there before, and turn the model "
             "week off; the data is left")
    instead.add_argument(
        model_week.FLAG, choices=model_week.CHOICES,
        help="turn the model week on or off and change nothing else: on, "
             "the status line reads Claude Code's OAuth token and sends it "
             "to Anthropic's usage endpoint, which fills the usage row's "
             "Fable slot")
    return parser


def report(asked):
    """The one thing the parsed command line `asked` for done, as the lines
    that report it."""
    if asked.remove:
        return remove()
    if asked.model_week is not None:
        return model_week.turn(asked.model_week)
    return set_up(asked.status_line)


def main(arguments=None):
    """The command line to a report on stdout; a failure is one stderr line
    and exit 1."""
    asked = _parser().parse_args(arguments)
    try:
        lines = report(asked)
    except Exception as error:
        sys.exit(_FAILED.format(error))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
