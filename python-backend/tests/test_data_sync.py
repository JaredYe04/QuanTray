"""DataSyncService tests with mocked external providers."""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from quantray.data.alpaca_data import AlpacaDataClient, MarketQuote
from quantray.data.sync import DataSyncService
from quantray.db.models import Base
from quantray.models import Bar


@pytest.fixture
def sync_service():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    downloader = MagicMock()
    alpaca = MagicMock(spec=AlpacaDataClient)
    alpaca.is_configured = True

    service = DataSyncService(
        Session,
        alpaca=alpaca,
        downloader=downloader,
        auto_seed=True,
    )
    return service, alpaca, downloader


def _sample_bar(day: int = 1) -> Bar:
    return Bar(
        timestamp=datetime(2024, 6, day),
        symbol="AAPL",
        open=170.0,
        high=172.0,
        low=169.0,
        close=171.0,
        volume=5_000_000.0,
    )


def test_sync_bars_prefers_alpaca(sync_service) -> None:
    service, alpaca, downloader = sync_service
    alpaca.get_bars.return_value = [_sample_bar(), _sample_bar(2)]
    start = datetime(2024, 6, 1)
    end = datetime(2024, 6, 2)

    result = service.sync_bars("AAPL", "1d", start, end)

    assert result.bars_synced == 2
    assert result.source == "alpaca"
    downloader.download_bars.assert_not_called()


def test_sync_bars_falls_back_to_yfinance(sync_service) -> None:
    service, alpaca, downloader = sync_service
    alpaca.get_bars.return_value = []
    downloader.download_bars.return_value = ([_sample_bar()], "yahoo")

    start = datetime(2024, 6, 1)
    end = datetime(2024, 6, 2)
    result = service.sync_bars("AAPL", "1d", start, end)

    assert result.bars_synced == 1
    assert result.source == "yahoo"


def test_get_bars_reads_db_before_sync(sync_service) -> None:
    service, alpaca, downloader = sync_service
    alpaca.get_bars.return_value = [_sample_bar()]
    start = datetime(2024, 6, 1)
    end = datetime(2024, 6, 1)
    service.sync_bars("AAPL", "1d", start, end)

    alpaca.get_bars.reset_mock()
    bars = service.get_bars("AAPL", "1d", start, end)
    assert len(bars) == 1
    alpaca.get_bars.assert_not_called()


def test_get_quote_from_alpaca(sync_service) -> None:
    service, alpaca, _ = sync_service
    alpaca.get_snapshot.return_value = MarketQuote(
        symbol="AAPL",
        last=172.5,
        bid=172.4,
        ask=172.6,
        volume=1_000_000.0,
        timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
        source="alpaca",
    )
    quote = service.get_quote("AAPL")
    assert quote is not None
    assert quote.last == 172.5
    assert quote.source == "alpaca"


def test_get_quote_falls_back_to_db_bar(sync_service) -> None:
    service, alpaca, downloader = sync_service
    alpaca.is_configured = False
    alpaca.get_snapshot.return_value = None
    alpaca.get_latest_quote.return_value = None
    downloader.download_bars.return_value = ([_sample_bar()], "yahoo")

    start = datetime(2024, 6, 1)
    end = datetime(2024, 6, 1)
    service.sync_bars("AAPL", "1d", start, end)

    quote = service.get_quote("AAPL")
    assert quote is not None
    assert quote.last == 171.0
    assert quote.source == "db"


def test_alpaca_client_parses_bars() -> None:
    client = AlpacaDataClient(api_key="key", api_secret="secret")
    payload = {
        "bars": [
            {
                "t": "2024-06-01T00:00:00Z",
                "o": 170.0,
                "h": 172.0,
                "l": 169.0,
                "c": 171.0,
                "v": 1000,
            }
        ]
    }
    with patch.object(client, "_request", return_value=payload):
        bars = client.get_bars(
            "AAPL",
            "1d",
            datetime(2024, 6, 1),
            datetime(2024, 6, 2),
        )
    assert len(bars) == 1
    assert bars[0].close == 171.0


def test_alpaca_skips_index_symbols() -> None:
    client = AlpacaDataClient(api_key="key", api_secret="secret")
    bars = client.get_bars("^GSPC", "1d", datetime(2024, 6, 1), datetime(2024, 6, 2))
    assert bars == []
