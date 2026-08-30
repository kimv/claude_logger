"""Logs "I am logging at <date and time>" every 2 seconds until interrupted.

It prints nothing itself: the logger writes rows and never formats. To watch
what this writes, run log_tail.py in a second terminal.

    cd logger && python3 logs_manual_tester.py
    python3 logger/log_tail.py
"""

import time
from datetime import datetime

from logger import Logger
from logs_config import LogsConfig

_INTERVAL_SECONDS = 2


def main():
    logger = Logger(LogsConfig())
    while True:
        now = datetime.now().strftime("%d%b%y-%H:%M:%S")
        logger.log("I am logging at {}".format(now))
        time.sleep(_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
