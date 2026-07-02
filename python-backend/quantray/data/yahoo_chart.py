"""Yahoo Finance chart API client (official JSON endpoint, no scraping library)."""

from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta, timezone

import httpx

from quantray.models import Bar

logger = logging.getLogger(__name__)

_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)

_INTERVAL_MAP = {
    "1m": "1m",
    "2m": "2m",
    "5m": "5m",
    "15m": "15m",
    "30m": "30m",
    "1h": "60m",
    "1d": "1d",
    "1wk": "1wk",
    "1mo": "1mo",
}

# Yahoo chart API limits intraday history windows.
_INTRADAY_MAX_DAYS = {
    "1m": 7,
    "2m": 60,
    "5m": 60,
    "15m": 60,
    "30m": 60,
    "1h": 730,
}


class YahooChartClient:
    """Fetch OHLCV via query1.finance.yahoo.com/v8/finance/chart."""

    def __init__(self, *, min_interval_sec: float = 0.35) -> None:
        self._min_interval = min_interval_sec
        self._last_request_at = 0.0

    def download_bars(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        interval: str = "1d",
    ) -> list[Bar]:
        symbol = symbol.upper()
        yahoo_interval = _INTERVAL_MAP.get(interval, interval)
        start_naive = start.replace(tzinfo=None)
        end_naive = end.replace(tzinfo=None)

        params: dict[str, str | int] = {
            "interval": yahoo_interval,
            "period1": int(start_naive.timestamp()),
            "period2": int(end_naive.timestamp()),
            "includePrePost": "false",
            "events": "div,splits",
        }

        if interval in _INTRADAY_MAX_DAYS:
            params.pop("period1", None)
            params.pop("period2", None)
            days = _INTRADAY_MAX_DAYS.get(interval, 7)
            params["range"] = f"{days}d"

        self._throttle()
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
        with httpx.Client(timeout=30.0, headers={"User-Agent": _USER_AGENT}) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()

        result = payload.get("chart", {}).get("result")
        if not result:
            error = payload.get("chart", {}).get("error")
            raise ValueError(error or f"No chart data for {symbol}")

        node = result[0]
        timestamps = node.get("timestamp") or []
        quote = (node.get("indicators", {}).get("quote") or [{}])[0]
        if not timestamps:
            raise ValueError(f"Empty chart series for {symbol}")

        bars: list[Bar] = []
        for idx, ts in enumerate(timestamps):
            o = quote.get("open", [None])[idx]
            h = quote.get("high", [None])[idx]
            l = quote.get("low", [None])[idx]
            c = quote.get("close", [None])[idx]
            v = quote.get("volume", [None])[idx]
            if c is None:
                continue
            timestamp = datetime.fromtimestamp(ts, tz=timezone.utc).replace(tzinfo=None)
            if timestamp < start_naive or timestamp > end_naive + timedelta(days=1):
                if interval not in _INTRADAY_MAX_DAYS:
                    continue
            bars.append(
                Bar(
                    timestamp=timestamp,
                    symbol=symbol,
                    open=float(o if o is not None else c),
                    high=float(h if h is not None else c),
                    low=float(l if l is not None else c),
                    close=float(c),
                    volume=float(v or 0.0),
                )
            )

        if not bars:
            raise ValueError(f"No usable OHLCV rows for {symbol}")
        return bars

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < self._min_interval:
            time.sleep(self._min_interval - elapsed)
        self._last_request_at = time.monotonic()
