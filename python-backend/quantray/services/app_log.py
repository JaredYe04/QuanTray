"""Persistent application logging to SQLite."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Callable

from quantray.db.repository import AppLogRepository

LOG_RETENTION_DAYS = 7


class DatabaseLogHandler(logging.Handler):
    """Writes log records to the app_logs table."""

    def __init__(self, session_factory: Callable) -> None:
        super().__init__()
        self._session_factory = session_factory

    def emit(self, record: logging.LogRecord) -> None:
        try:
            ts = datetime.fromtimestamp(record.created, tz=timezone.utc).replace(tzinfo=None)
            with self._session_factory() as session:
                AppLogRepository(session).append(
                    level=record.levelname,
                    logger=record.name,
                    message=self.format(record),
                    timestamp=ts,
                )
        except Exception:
            self.handleError(record)


def setup_app_logging(session_factory: Callable) -> DatabaseLogHandler:
    """Attach DB handler and purge logs older than retention window."""
    with session_factory() as session:
        removed = AppLogRepository(session).delete_older_than(days=LOG_RETENTION_DAYS)
        if removed:
            logging.getLogger(__name__).info("Purged %s app log entries older than %s days", removed, LOG_RETENTION_DAYS)

    handler = DatabaseLogHandler(session_factory)
    handler.setLevel(logging.INFO)
    handler.setFormatter(logging.Formatter("%(message)s"))

    root = logging.getLogger()
    if not any(isinstance(h, DatabaseLogHandler) for h in root.handlers):
        root.addHandler(handler)
    root.setLevel(logging.INFO)

    for name in ("quantray", "uvicorn", "uvicorn.error"):
        logging.getLogger(name).setLevel(logging.INFO)

    return handler
