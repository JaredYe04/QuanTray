"""SQLite persistence layer for QuanTray.

Schema and session — see docs/INTEGRATION.md at repo root.
Tables: instruments, bars, quotes, sync_cursors, watchlists, watchlist_items.
"""

from quantray.db.repository import (
    BarRepository,
    InstrumentRepository,
    QuoteRepository,
    SyncCursorRepository,
    WatchlistRepository,
)
from quantray.db.seed import seed_all
from quantray.db.session import get_engine, get_session, init_db

__all__ = [
    "BarRepository",
    "InstrumentRepository",
    "QuoteRepository",
    "SyncCursorRepository",
    "WatchlistRepository",
    "get_engine",
    "get_session",
    "init_db",
    "seed_all",
]
