"""Which database a tailing script watches: the --db and --env pair.

log_tail.py, file_read_tail.py and session_panel.py all offer the same choice
and used to spell it out three times, byte for byte. One decision — dev is the
database logs.config names, test is the newest of the ones the unit suites
under logger/ write, and --db overrides both — so one module.

The three scripts share nothing else and get no common parser base class: what
they have in common is this option, not their command lines.
"""

import glob
import os

from logs_config import LogsConfig

DEFAULT_ENV = "dev"
_ENV_CHOICES = (DEFAULT_ENV, "test")

# Where the unit test suites under logger/ point their own databases; --env
# test lets a person watch those same rows live instead of setting
# CLAUDE_HARNESS_LOGS_ROOT by hand. Each suite names its database after the
# test that writes it, so there is no app.db here to resolve to and the newest
# file in the directory is the run a person is watching.
_TEST_LOGS_ROOT = "./test_logs"


def add_arguments(parser):
    """Give a parser the --db and --env pair, with their shared help."""
    parser.add_argument(
        "--db", default=None,
        help="database to watch (default: resolved from --env)")
    parser.add_argument(
        "--env", choices=_ENV_CHOICES, default=DEFAULT_ENV,
        help="which database --db defaults to: dev is the one in "
             "logs.config, test is the newest the unit tests under logger/ "
             "have written (default: %(default)s)")


def resolve_db_path(env):
    """The database --env selects, absent an explicit --db override."""
    if env == "test":
        return _newest_test_db()
    return LogsConfig().db_path


def _newest_test_db():
    """The test database written most recently, or a stop rather than a silence.

    Resolving to the config's app.db instead opened a path no suite writes, and
    a tailer given a file that is not there prints nothing at all, for ever.
    """
    root = LogsConfig(root_path_override=_TEST_LOGS_ROOT).logs_root_path
    found = glob.glob(os.path.join(root, "*.db"))
    if not found:
        raise FileNotFoundError(
            "No test database under {} — run a suite under logger/ first, or "
            "name one with --db".format(root))
    return max(found, key=os.path.getmtime)
