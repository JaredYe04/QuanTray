"""Historical OHLCV download and persistence."""

from __future__ import annotations

import csv
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterable

import numpy as np
import pandas as pd

from quantray.data.finnhub_data import FinnhubDataClient
from quantray.data.yahoo_chart import YahooChartClient
from quantray.models import Bar

logger = logging.getLogger(__name__)


class DataDownloader:
    """Multi-provider OHLCV downloader with local cache and demo fallback."""

    def __init__(
        self,
        storage_dir: Path,
        *,
        use_mock_on_failure: bool = True,
        yahoo: YahooChartClient | None = None,
        finnhub: FinnhubDataClient | None = None,
    ) -> None:
        self.storage_dir = storage_dir
        self.use_mock_on_failure = use_mock_on_failure
        self.yahoo = yahoo or YahooChartClient()
        self.finnhub = finnhub or FinnhubDataClient()
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def download_bars(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        interval: str = "1d",
    ) -> tuple[list[Bar], str]:
        symbol = symbol.upper()
        providers: list[tuple[str, Callable[[], list[Bar]]]] = [
            ("yahoo", lambda: self.yahoo.download_bars(symbol, start, end, interval)),
        ]
        if self.finnhub.is_configured:
            providers.append(
                ("finnhub", lambda: self.finnhub.download_bars(symbol, start, end, interval)),
            )
        providers.append(
            ("yfinance", lambda: self._download_yfinance(symbol, start, end, interval)),
        )

        for source, fetch in providers:
            try:
                bars = fetch()
                if bars:
                    self.save_bars(bars, symbol, interval, fmt="parquet")
                    return bars, source
            except Exception as exc:
                logger.warning("%s download failed for %s: %s", source, symbol, exc)

        cached = self.load_bars(symbol, interval, fmt="parquet")
        if cached:
            filtered = self._filter_bars(cached, start, end)
            if filtered:
                return filtered, "cache"

        cached = self.load_bars(symbol, interval, fmt="csv")
        if cached:
            filtered = self._filter_bars(cached, start, end)
            if filtered:
                return filtered, "cache"

        if self.use_mock_on_failure:
            logger.info("Generating demo bars for %s", symbol)
            return self.generate_mock_bars(symbol, start, end, interval), "demo"

        return [], "none"

    def _download_yfinance(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        interval: str,
    ) -> list[Bar]:
        import yfinance as yf

        ticker = yf.Ticker(symbol)
        df = ticker.history(
            start=start.date(),
            end=end.date(),
            interval=interval,
            auto_adjust=False,
        )
        if df.empty:
            raise ValueError(f"No data returned for {symbol}")

        bars: list[Bar] = []
        for ts, row in df.iterrows():
            timestamp = ts.to_pydatetime()
            if timestamp.tzinfo is not None:
                timestamp = timestamp.astimezone(timezone.utc).replace(tzinfo=None)
            bars.append(
                Bar(
                    timestamp=timestamp,
                    symbol=symbol,
                    open=float(row["Open"]),
                    high=float(row["High"]),
                    low=float(row["Low"]),
                    close=float(row["Close"]),
                    volume=float(row["Volume"]),
                )
            )
        return bars

    @staticmethod
    def generate_mock_bars(
        symbol: str,
        start: datetime,
        end: datetime,
        interval: str = "1d",
    ) -> list[Bar]:
        symbol = symbol.upper()
        step = _interval_to_timedelta(interval)
        if step is None:
            step = timedelta(days=1)

        seed = sum(ord(c) for c in symbol) % 10_000
        rng = np.random.default_rng(seed)
        price = 150.0 if symbol == "AAPL" else 100.0

        bars: list[Bar] = []
        current = start.replace(tzinfo=None)
        end_naive = end.replace(tzinfo=None)
        while current <= end_naive:
            drift = rng.normal(0.0, 0.015)
            open_price = price
            close_price = max(0.01, open_price * (1.0 + drift))
            high_price = max(open_price, close_price) * (1.0 + abs(rng.normal(0.0, 0.005)))
            low_price = min(open_price, close_price) * (1.0 - abs(rng.normal(0.0, 0.005)))
            volume = float(rng.integers(1_000_000, 50_000_000))
            bars.append(
                Bar(
                    timestamp=current,
                    symbol=symbol,
                    open=round(open_price, 4),
                    high=round(high_price, 4),
                    low=round(low_price, 4),
                    close=round(close_price, 4),
                    volume=volume,
                )
            )
            price = close_price
            current += step
        return bars

    def save_bars(
        self,
        bars: list[Bar],
        symbol: str,
        interval: str,
        fmt: str = "parquet",
    ) -> Path:
        symbol = symbol.upper()
        path = self._file_path(symbol, interval, fmt)
        df = self._bars_to_dataframe(bars)
        if fmt == "parquet":
            df.to_parquet(path, index=False)
        elif fmt == "csv":
            df.to_csv(path, index=False)
        else:
            raise ValueError(f"Unsupported format: {fmt}")
        return path

    def load_bars(self, symbol: str, interval: str, fmt: str = "parquet") -> list[Bar]:
        symbol = symbol.upper()
        path = self._file_path(symbol, interval, fmt)
        if not path.exists():
            return []
        if fmt == "parquet":
            df = pd.read_parquet(path)
        elif fmt == "csv":
            df = pd.read_csv(path)
        else:
            raise ValueError(f"Unsupported format: {fmt}")
        return self._dataframe_to_bars(df, symbol)

    def _file_path(self, symbol: str, interval: str, fmt: str) -> Path:
        ext = "parquet" if fmt == "parquet" else "csv"
        return self.storage_dir / f"{symbol}_{interval}.{ext}"

    @staticmethod
    def _bars_to_dataframe(bars: Iterable[Bar]) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {
                    "timestamp": bar.timestamp.isoformat(),
                    "symbol": bar.symbol,
                    "open": bar.open,
                    "high": bar.high,
                    "low": bar.low,
                    "close": bar.close,
                    "volume": bar.volume,
                }
                for bar in bars
            ]
        )

    @staticmethod
    def _dataframe_to_bars(df: pd.DataFrame, default_symbol: str) -> list[Bar]:
        bars: list[Bar] = []
        for _, row in df.iterrows():
            ts = row["timestamp"]
            if isinstance(ts, str):
                timestamp = datetime.fromisoformat(ts)
            else:
                timestamp = pd.Timestamp(ts).to_pydatetime()
            if timestamp.tzinfo is not None:
                timestamp = timestamp.astimezone(timezone.utc).replace(tzinfo=None)
            bars.append(
                Bar(
                    timestamp=timestamp,
                    symbol=str(row.get("symbol", default_symbol)),
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=float(row["close"]),
                    volume=float(row["volume"]),
                )
            )
        return bars

    @staticmethod
    def _filter_bars(bars: list[Bar], start: datetime, end: datetime) -> list[Bar]:
        start_naive = start.replace(tzinfo=None)
        end_naive = end.replace(tzinfo=None)
        return [b for b in bars if start_naive <= b.timestamp.replace(tzinfo=None) <= end_naive]

    def export_csv(self, bars: list[Bar], path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=["timestamp", "symbol", "open", "high", "low", "close", "volume"],
            )
            writer.writeheader()
            for bar in bars:
                writer.writerow(
                    {
                        "timestamp": bar.timestamp.isoformat(),
                        "symbol": bar.symbol,
                        "open": bar.open,
                        "high": bar.high,
                        "low": bar.low,
                        "close": bar.close,
                        "volume": bar.volume,
                    }
                )


def _interval_to_timedelta(interval: str) -> timedelta | None:
    mapping = {
        "1m": timedelta(minutes=1),
        "2m": timedelta(minutes=2),
        "5m": timedelta(minutes=5),
        "15m": timedelta(minutes=15),
        "30m": timedelta(minutes=30),
        "1h": timedelta(hours=1),
        "1d": timedelta(days=1),
        "1wk": timedelta(weeks=1),
        "1mo": timedelta(days=30),
    }
    return mapping.get(interval)
