"""Logs "I am logging at <date and time>" every 2 seconds until interrupted."""

import time
from datetime import datetime

from logger import Logger, LogsConfig

_INTERVAL_SECONDS = 2


def main():
    logger = Logger(LogsConfig())
    while True:
        now = datetime.now().strftime("%d%b%y-%H:%M:%S")
        logger.log("I am logging at {}".format(now))
        time.sleep(_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
