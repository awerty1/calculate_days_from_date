"""Application logging setup: dated UTF-8 file logs."""

import logging
import os
from pathlib import Path

from . import cli


LOGGER_NAME = "calc_days"
LOG_DIR_NAME = "logs"
LOG_LEVEL_ENV = "CALCDAYS_LOG_LEVEL"
DEFAULT_LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s %(levelname)s %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def default_log_dir():
    """Return the default base directory for log files."""
    return cli.default_app_dir() / LOG_DIR_NAME


def log_path(report_date, log_dir=None):
    """Return the dated log file path for the report date."""
    base_dir = Path(log_dir if log_dir is not None else default_log_dir())
    return base_dir / f"calc_days_{report_date.isoformat()}.log"


def resolve_log_level(level_name=None):
    """Resolve a log level from an argument or CALCDAYS_LOG_LEVEL."""
    if level_name is None:
        level_name = os.environ.get(LOG_LEVEL_ENV, DEFAULT_LOG_LEVEL)
    normalized = str(level_name).strip().upper()
    return logging.getLevelNamesMapping().get(normalized, logging.INFO)


def configure_logging(report_date, log_dir=None, level=None):
    """Configure the application file logger and return it."""
    path = log_path(report_date, log_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    close_logging()

    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(resolve_log_level(level))
    logger.propagate = False
    handler = logging.FileHandler(path, encoding="utf-8")
    handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT))
    logger.addHandler(handler)
    return logger


def get_logger():
    """Return the application logger without changing its configuration."""
    return logging.getLogger(LOGGER_NAME)


def close_logging():
    """Close and remove all handlers of the application logger."""
    logger = logging.getLogger(LOGGER_NAME)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
