"""Cached bar storage backed by SQLite with sync-on-miss."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Callable

from quantray.data.downloader import DataDownloader
from quantray.data.sync import DataSyncService
from quantray.models import Bar

CacheKey = tuple[str, str, str, str]


class DataStorage:
    """Persistent bar storage with in-memory cache."""

    def __init__(
        self,
        data_dir: Path,
        downloader: DataDownloader | None = None,
        use_mock_on_failure: bool = True,
        sync_service: DataSyncService | None = None,
    ) -> None:
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.downloader = downloader or DataDownloader(data_dir, use_mock_on_failure=use_mock_on_failure)
        self.sync_service = sync_service
        self.use_mock_on_failure = use_mock_on_failure
        self._cache: dict[CacheKey, list[Bar]] = {}

    def get_history(
        self,
        symbol: str,
        interval: str,
        start: datetime,
        end: datetime,
        *,
        refresh: bool = False,
    ) -> list[Bar]:
        symbol = symbol.upper()
        cache_key = (
            symbol,
            interval,
            start.isoformat(),
            end.isoformat(),
        )
        if not refresh and cache_key in self._cache:
            return list(self._cache[cache_key])

        if self.sync_service is not None:
            bars = self.sync_service.get_bars(symbol, interval, start, end, refresh=refresh)
            self._cache[cache_key] = bars
            return list(bars)

        bars = self.load_bars(symbol, interval)
        if not bars or refresh:
            bars, _source = self.downloader.download_bars(symbol, start, end, interval)
            if bars:
                self.save_bars(bars, symbol, interval)

        filtered = self.downloader._filter_bars(bars, start, end)
        if not filtered and bars and not refresh:
            filtered = bars
        self._cache[cache_key] = filtered
        return list(filtered)

    def save_bars(self, bars: list[Bar], symbol: str, interval: str) -> Path:
        symbol = symbol.upper()
        path = self.downloader.save_bars(bars, symbol, interval, fmt="parquet")
        self._invalidate_symbol(symbol, interval)
        return path

    def load_bars(self, symbol: str, interval: str) -> list[Bar]:
        symbol = symbol.upper()
        bars = self.downloader.load_bars(symbol, interval, fmt="parquet")
        if bars:
            return bars
        return self.downloader.load_bars(symbol, interval, fmt="csv")

    def preload(self, symbol: str, interval: str, start: datetime, end: datetime) -> list[Bar]:
        return self.get_history(symbol, interval, start, end, refresh=False)

    def clear_cache(self) -> None:
        self._cache.clear()

    def _invalidate_symbol(self, symbol: str, interval: str) -> None:
        keys_to_remove = [
            key for key in self._cache if key[0] == symbol and key[1] == interval
        ]
        for key in keys_to_remove:
            del self._cache[key]

    def with_cache(
        self,
        symbol: str,
        interval: str,
        start: datetime,
        end: datetime,
        loader: Callable[[], list[Bar]],
    ) -> list[Bar]:
        cache_key = (symbol.upper(), interval, start.isoformat(), end.isoformat())
        if cache_key in self._cache:
            return list(self._cache[cache_key])
        bars = loader()
        self._cache[cache_key] = bars
        return list(bars)
