"""What the user of this machine turned on, kept as `options.json` in the
per-user folder; per notes/features/telemetry/adrs/modelWeekOptIn.md.

An option is on only while the file says `true` under its name: a file that
is missing, cannot be read or says anything else leaves it off.
"""

import json
import os

from panel import atomic_file, config, private_folder

MODEL_WEEK = "model_week"

_FILE_NAME = "options.json"
_MODE = 0o600
_INDENT = 2


def path():
    """The options file, whether or not it exists yet."""
    return os.path.join(config.home_path(), _FILE_NAME)


def is_on(name):
    """Whether the option called `name` was turned on."""
    return _read().get(name) is True


def turn(name, on):
    """Writes the option called `name` down as on or off, every other option
    the file names left as it was."""
    options = dict(_read(), **{name: bool(on)})
    private_folder.make(config.home_path())
    text = json.dumps(options, indent=_INDENT, sort_keys=True) + "\n"
    atomic_file.swap_in(path(), text, _MODE)


def _read():
    """The file as a dict, empty when it is missing or holds anything else."""
    try:
        with open(path(), encoding="utf-8") as handle:
            options = json.load(handle)
    except (OSError, ValueError):
        return {}
    return options if isinstance(options, dict) else {}
