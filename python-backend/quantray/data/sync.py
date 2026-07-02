"""Data synchronization service — Alpaca primary, Yahoo fallback with full-history backfill."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable

from sqlalchemy.orm import Session, sessionmaker

from quantray.data.alpaca_data import AlpacaDataClient, MarketQuote
from quantray.data.downloader import DataDownloader
from quantray.data.instrument_enricher import InstrumentEnricher
from quantray.db.repository import (
    BarRepository,
    InstrumentRepository,
    QuoteRepository,
    SyncCursorRepository,
)
from quantray.db.seed import seed_all
from quantray.db.session import init_db
from quantray.models import Bar

logger = logging.getLogger(__name__)

INTRADAY_INTERVALS = {"1m", "5m"}
DAILY_INTERVALS = {"1d", "1wk", "1mo"}
FULL_HISTORY_START = datetime(1980, 1, 1)
CHUNK_YEARS = 5


@dataclass
class SyncResult:
    symbol: str
    interval: str
    bars_synced: int
    source: str


class DataSyncService:
    """Dual-source market data sync with SQLite persistence."""

    def __init__(
        self,
        session_factory: Callable[[], Session],
        *,
        alpaca: AlpacaDataClient | None = None,
        downloader: DataDownloader | None = None,
        enricher: InstrumentEnricher | None = None,
        auto_seed: bool = True,
    ) -> None:
        self._session_factory = session_factory
        self.alpaca = alpaca or AlpacaDataClient()
        self.downloader = downloader
        self.enricher = enricher or InstrumentEnricher()
        if auto_seed:
            init_db()
            with self._session() as session:
                seed_all(session)

    def _session(self) -> Session:
        return self._session_factory()

    def ensure_instrument(self, symbol: str) -> None:
        symbol = symbol.upper()
        with self._session() as session:
            repo = InstrumentRepository(session)
            row = repo.get(symbol)
            if row is not None:
                return
            enriched = self.enricher.enrich(symbol)
            repo.upsert(
                symbol,
                name_en=symbol,
                name_zh=enriched.get("name_zh", ""),
                asset_class="stock",
            )

    def get_bars(
        self,
        symbol: str,
        interval: str,
        start: datetime,
        end: datetime,
        *,
        refresh: bool = False,
    ) -> list[Bar]:
        symbol = symbol.upper()
        start_naive = start.replace(tzinfo=None)
        end_naive = end.replace(tzinfo=None)

        if not refresh:
            with self._session() as session:
                bar_repo = BarRepository(session)
                bars = bar_repo.get_bars_by_range(symbol, interval, start_naive, end_naive)
                if bars:
                    earliest, _ = bar_repo.get_bounds(symbol, interval)
                    if earliest is None or earliest <= start_naive + timedelta(days=1):
                        return bars
                    # gap before requested start — backfill
                    self._backfill_before(symbol, interval, start_naive, earliest)
                    return bar_repo.get_bars_by_range(symbol, interval, start_naive, end_naive)

        self.sync_bars(symbol, interval, start_naive, end_naive, full=False)
        with self._session() as session:
            return BarRepository(session).get_bars_by_range(
                symbol, interval, start_naive, end_naive
            )

    def sync_bars(
        self,
        symbol: str,
        interval: str,
        start: datetime,
        end: datetime,
        *,
        full: bool = False,
    ) -> SyncResult:
        symbol = symbol.upper()
        self.ensure_instrument(symbol)

        if full:
            return self._sync_full(symbol, interval, end)

        bars, source = self._fetch_bars(symbol, interval, start, end)
        count = 0
        with self._session() as session:
            if bars:
                count = BarRepository(session).upsert_bars(bars, interval, source)
            self._update_cursor(session, symbol, interval, source, "ok" if bars else "empty")
        return SyncResult(symbol=symbol, interval=interval, bars_synced=count, source=source)

    def _sync_full(self, symbol: str, interval: str, end: datetime) -> SyncResult:
        end_naive = end.replace(tzinfo=None)
        total = 0
        source = "none"

        if interval in INTRADAY_INTERVALS:
            start = end_naive - timedelta(days=7 if interval == "1m" else 60)
            bars, source = self._fetch_bars(symbol, interval, start, end_naive)
            with self._session() as session:
                if bars:
                    total = BarRepository(session).upsert_bars(bars, interval, source)
                self._update_cursor(session, symbol, interval, source, "ok" if bars else "empty")
            return SyncResult(symbol=symbol, interval=interval, bars_synced=total, source=source)

        start = FULL_HISTORY_START
        chunk_end = end_naive
        while start < chunk_end:
            chunk_start = max(start, chunk_end - timedelta(days=365 * CHUNK_YEARS))
            bars, chunk_source = self._fetch_bars(symbol, interval, chunk_start, chunk_end)
            if bars:
                source = chunk_source
                with self._session() as session:
                    total += BarRepository(session).upsert_bars(bars, interval, source)
            chunk_end = chunk_start - timedelta(days=1)
            if not bars:
                break

        with self._session() as session:
            self._update_cursor(session, symbol, interval, source, "ok" if total else "empty")
        return SyncResult(symbol=symbol, interval=interval, bars_synced=total, source=source)

    def _backfill_before(
        self,
        symbol: str,
        interval: str,
        requested_start: datetime,
        db_earliest: datetime,
    ) -> None:
        gap_end = db_earliest - timedelta(days=1)
        if gap_end <= requested_start:
            return
        self.sync_bars(symbol, interval, requested_start, gap_end, full=False)

    def _update_cursor(
        self,
        session: Session,
        symbol: str,
        interval: str,
        source: str,
        status: str,
    ) -> None:
        bar_repo = BarRepository(session)
        earliest, latest = bar_repo.get_bounds(symbol, interval)
        count = bar_repo.count_bars(symbol, interval)
        SyncCursorRepository(session).upsert(
            symbol,
            interval,
            last_sync_at=datetime.now(timezone.utc).replace(tzinfo=None),
            source=source,
            status=status,
            earliest_ts=earliest,
            latest_ts=latest,
            bar_count=count,
        )

    def _fetch_bars(
        self,
        symbol: str,
        interval: str,
        start: datetime,
        end: datetime,
    ) -> tuple[list[Bar], str]:
        if interval in DAILY_INTERVALS or interval in INTRADAY_INTERVALS:
            if self.alpaca.is_configured:
                try:
                    bars = self.alpaca.get_bars(symbol, interval, start, end)
                    if bars:
                        return bars, "alpaca"
                except Exception as exc:
                    logger.warning("Alpaca bars failed for %s: %s", symbol, exc)

        if self.downloader is not None:
            try:
                fetch_start, fetch_end = self._yfinance_window(interval, start, end)
                bars, source = self.downloader.download_bars(
                    symbol, fetch_start, fetch_end, interval
                )
                if bars:
                    return bars, source
            except Exception as exc:
                logger.warning("Downloader bars failed for %s: %s", symbol, exc)

        return [], "none"

    @staticmethod
    def _yfinance_window(
        interval: str,
        start: datetime,
        end: datetime,
    ) -> tuple[datetime, datetime]:
        if interval in INTRADAY_INTERVALS:
            days = 7 if interval == "1m" else 60
            window_start = max(start, end - timedelta(days=days))
            return window_start, end
        return start, end

    def get_quote(self, symbol: str) -> MarketQuote | None:
        symbol = symbol.upper()
        if self.alpaca.is_configured:
            quote = self.alpaca.get_snapshot(symbol)
            if quote is None:
                quote = self.alpaca.get_latest_quote(symbol)
            if quote is not None:
                with self._session() as session:
                    QuoteRepository(session).upsert_quote(
                        symbol,
                        last=quote.last,
                        bid=quote.bid,
                        ask=quote.ask,
                        volume=quote.volume,
                        timestamp=quote.timestamp,
                    )
                return quote

        with self._session() as session:
            bar = BarRepository(session).get_latest_bar(symbol, "1d")
            if bar is not None:
                spread = max(bar.close * 0.0001, 0.01)
                return MarketQuote(
                    symbol=symbol,
                    last=bar.close,
                    bid=round(bar.close - spread / 2, 4),
                    ask=round(bar.close + spread / 2, 4),
                    volume=bar.volume,
                    timestamp=bar.timestamp,
                    source="db",
                )

        if self.downloader is not None:
            try:
                end = datetime.now(timezone.utc).replace(tzinfo=None)
                start = end - timedelta(days=30)
                bars, source = self.downloader.download_bars(symbol, start, end, "1d")
                if bars:
                    bar = bars[-1]
                    with self._session() as session:
                        BarRepository(session).upsert_bars(bars, "1d", source)
                    spread = max(bar.close * 0.0001, 0.01)
                    return MarketQuote(
                        symbol=symbol,
                        last=bar.close,
                        bid=round(bar.close - spread / 2, 4),
                        ask=round(bar.close + spread / 2, 4),
                        volume=bar.volume,
                        timestamp=bar.timestamp,
                        source=source,
                    )
            except Exception as exc:
                logger.warning("Quote download fallback failed for %s: %s", symbol, exc)

        return None

    def search_symbols(
        self,
        *,
        search: str | None = None,
        asset_class: str | None = None,
        featured: bool = False,
        tag: str | None = None,
        limit: int = 50,
    ) -> list[dict]:
        import json

        with self._session() as session:
            rows = InstrumentRepository(session).list_instruments(
                search=search,
                asset_class=asset_class,
                featured=featured,
                tag=tag,
                limit=limit,
            )
            return [
                {
                    "symbol": row.symbol,
                    "name": row.name_en or row.name,
                    "name_en": row.name_en or row.name,
                    "name_zh": row.name_zh,
                    "short_name": row.short_name,
                    "asset_class": row.asset_class,
                    "exchange": row.exchange,
                    "currency": row.currency,
                    "tags": json.loads(row.tags or "[]"),
                }
                for row in rows
            ]

    def get_instrument(self, symbol: str) -> dict | None:
        import json

        with self._session() as session:
            row = InstrumentRepository(session).get(symbol)
            if row is None:
                return None
            return {
                "symbol": row.symbol,
                "name": row.name_en or row.name,
                "name_en": row.name_en or row.name,
                "name_zh": row.name_zh,
                "short_name": row.short_name,
                "asset_class": row.asset_class,
                "exchange": row.exchange,
                "currency": row.currency,
                "tags": json.loads(row.tags or "[]"),
            }

    def update_instrument(self, symbol: str, **fields) -> dict | None:
        with self._session() as session:
            row = InstrumentRepository(session).update(symbol, **fields)
            if row is None:
                return None
            return self.get_instrument(symbol)


def create_sync_service(
    session_factory: sessionmaker | Callable[[], Session],
    data_dir,
    *,
    alpaca: AlpacaDataClient | None = None,
) -> DataSyncService:
    downloader = DataDownloader(data_dir, use_mock_on_failure=True)
    return DataSyncService(
        session_factory,
        alpaca=alpaca,
        downloader=downloader,
        auto_seed=True,
    )
