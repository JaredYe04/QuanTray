"""US equity market session helpers."""

from __future__ import annotations

from datetime import datetime, time
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")


def us_market_session(now: datetime | None = None) -> str:
    """Return session state: open, pre, post, or closed."""
    dt = now or datetime.now(ET)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ET)
    else:
        dt = dt.astimezone(ET)

    if dt.weekday() >= 5:
        return "closed"

    t = dt.time()
    if time(4, 0) <= t < time(9, 30):
        return "pre"
    if time(9, 30) <= t < time(16, 0):
        return "open"
    if time(16, 0) <= t < time(20, 0):
        return "post"
    return "closed"
