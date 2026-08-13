"""Application logging setup plus an in-memory ring buffer for the GUI log viewer."""
from __future__ import annotations

import logging
from collections import deque
from typing import Deque, Dict, List

from . import paths

_MAX_RECORDS = 2000
_records: Deque[Dict[str, str]] = deque(maxlen=_MAX_RECORDS)


class RingBufferHandler(logging.Handler):
    """Keeps recent log records so the GUI can display them without secrets."""

    def emit(self, record: logging.LogRecord) -> None:  # pragma: no cover - trivial
        try:
            _records.append(
                {
                    "time": self.format_time(record),
                    "level": record.levelname,
                    "message": record.getMessage(),
                }
            )
        except Exception:
            pass

    @staticmethod
    def format_time(record: logging.LogRecord) -> str:
        import datetime

        return datetime.datetime.fromtimestamp(record.created).strftime(
            "%Y-%m-%d %H:%M:%S"
        )


def get_records() -> List[Dict[str, str]]:
    return list(_records)


def clear_records() -> None:
    _records.clear()


_configured = False


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    global _configured
    logger = logging.getLogger("ccu")
    if _configured:
        return logger
    logger.setLevel(level)

    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")

    stream = logging.StreamHandler()
    stream.setFormatter(fmt)
    logger.addHandler(stream)

    try:
        file_handler = logging.FileHandler(paths.app_log_file(), encoding="utf-8")
        file_handler.setFormatter(fmt)
        logger.addHandler(file_handler)
    except Exception:
        pass

    logger.addHandler(RingBufferHandler())
    logger.propagate = False
    _configured = True
    return logger


def get_logger() -> logging.Logger:
    return logging.getLogger("ccu")
