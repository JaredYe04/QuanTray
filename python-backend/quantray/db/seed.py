"""Seed default instruments and watchlists."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from quantray.db.models import WatchlistItemRow, WatchlistRow
from quantray.db.repository import InstrumentRepository, WatchlistRepository
from quantray.db.seed_data import (
    DEFAULT_WATCHLIST_NAME,
    DEFAULT_WATCHLIST_SYMBOLS,
    SEED_INSTRUMENTS,
)


def seed_instruments(session: Session) -> int:
    repo = InstrumentRepository(session)
    count = 0
    for item in SEED_INSTRUMENTS:
        repo.upsert(
            item["symbol"],
            name_en=item.get("name_en", item.get("name", "")),
            name_zh=item.get("name_zh", ""),
            short_name=item.get("short_name", ""),
            asset_class=item["asset_class"],
            exchange=item.get("exchange", ""),
            currency="USD",
            tags=item.get("tags", []),
        )
        count += 1
    return count


def seed_default_watchlist(session: Session) -> WatchlistRow | None:
    existing = session.scalars(
        select(WatchlistRow).where(WatchlistRow.name == DEFAULT_WATCHLIST_NAME)
    ).first()
    if existing is not None:
        wl_repo = WatchlistRepository(session)
        wl = wl_repo.get(existing.id)
        if wl is not None:
            for symbol in DEFAULT_WATCHLIST_SYMBOLS:
                wl_repo.add_symbol(wl.id, symbol)
        return existing

    wl_repo = WatchlistRepository(session)
    wl = wl_repo.create(DEFAULT_WATCHLIST_NAME)
    for symbol in DEFAULT_WATCHLIST_SYMBOLS:
        wl.items.append(WatchlistItemRow(watchlist_id=wl.id, symbol=symbol))
    session.commit()
    session.refresh(wl)
    return wl


def seed_all(session: Session) -> None:
    seed_instruments(session)
    seed_default_watchlist(session)
