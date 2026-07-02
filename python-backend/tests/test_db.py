"""Database repository tests."""

from __future__ import annotations

from datetime import datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from quantray.db.models import Base
from quantray.db.repository import (
    BarRepository,
    InstrumentRepository,
    WatchlistRepository,
)
from quantray.db.seed import SEED_INSTRUMENTS, seed_all, seed_instruments
from quantray.models import Bar


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()
    try:
        yield session
    finally:
        session.close()


def test_seed_instruments(db_session) -> None:
    count = seed_instruments(db_session)
    assert count == len(SEED_INSTRUMENTS)
    rows = InstrumentRepository(db_session).list_instruments(limit=100)
    symbols = {row.symbol for row in rows}
    assert "AAPL" in symbols
    assert "^GSPC" in symbols
    assert "SPY" in symbols


def test_upsert_and_get_bars(db_session) -> None:
    repo = BarRepository(db_session)
    bars = [
        Bar(
            timestamp=datetime(2024, 1, 1),
            symbol="AAPL",
            open=100.0,
            high=105.0,
            low=99.0,
            close=104.0,
            volume=1_000_000.0,
        ),
        Bar(
            timestamp=datetime(2024, 1, 2),
            symbol="AAPL",
            open=104.0,
            high=106.0,
            low=103.0,
            close=105.5,
            volume=1_200_000.0,
        ),
    ]
    inserted = repo.upsert_bars(bars, "1d", "test")
    assert inserted == 2

    updated = bars[0].model_copy(update={"close": 104.5})
    repo.upsert_bars([updated], "1d", "test")
    result = repo.get_bars_by_range(
        "AAPL",
        "1d",
        datetime(2024, 1, 1),
        datetime(2024, 1, 2),
    )
    assert len(result) == 2
    assert result[0].close == 104.5


def test_instrument_crud(db_session) -> None:
    inst_repo = InstrumentRepository(db_session)
    row = inst_repo.upsert(
        "TEST",
        name="Test Corp",
        asset_class="stock",
        exchange="NYSE",
    )
    assert row.symbol == "TEST"
    assert inst_repo.get("TEST") is not None

    matches = inst_repo.list_instruments(search="test", limit=10)
    assert len(matches) == 1

    assert inst_repo.delete("TEST") is True
    assert inst_repo.get("TEST") is None


def test_watchlist_operations(db_session) -> None:
    seed_all(db_session)
    wl_repo = WatchlistRepository(db_session)
    watchlists = wl_repo.list_all()
    assert len(watchlists) >= 1

    wl = wl_repo.create("Tech")
    wl = wl_repo.add_symbol(wl.id, "NVDA")
    assert "NVDA" in [item.symbol for item in wl.items]

    assert wl_repo.remove_symbol(wl.id, "NVDA") is True
    refreshed = wl_repo.get(wl.id)
    assert refreshed is not None
    assert "NVDA" not in [item.symbol for item in refreshed.items]
