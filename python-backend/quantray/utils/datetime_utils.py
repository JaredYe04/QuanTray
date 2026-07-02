"""Normalize datetimes for SQLite / bar comparisons (naive UTC)."""

from __future__ import annotations

from datetime import datetime, timezone


def normalize_dt(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value
