import logging

from pathlib import Path
from logging.handlers import RotatingFileHandler


LOG_DIR = Path(__file__).resolve().parents[1] / "logs"

LOG_DIR.mkdir(parents=True, exist_ok=True)


def setup_logging():

    handler = RotatingFileHandler(
        filename=LOG_DIR / "application.log",
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | "
        "%(name)s | %(message)s"
    )

    handler.setFormatter(formatter)

    logger = logging.getLogger("industrial")

    logger.setLevel(logging.INFO)

    if not logger.handlers:
        logger.addHandler(handler)
    else:
        handler.close()

    logger.propagate = False

    return logger