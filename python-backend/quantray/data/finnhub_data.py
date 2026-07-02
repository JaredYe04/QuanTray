"""Finnhub market data client (optional API key, official REST)."""

from __future__ import annotations

import logging
import os
import time
from datetime import datetime, timezone

import httpx

from quantray.models import Bar

logger = logging.getLogger(__name__)

_RESOLUTION_MAP = {
    "1m": "1",
    "5m": "5",
    "15m": "15",
    "30m": "30",
    "1h": "60",
    "1d": "D",
    "1wk": "W",
    "1mo": "M",
}


class FinnhubDataClient:
    """Official Finnhub candles API — 60 calls/min on free tier."""

    BASE_URL = "https://finnhub.io/api/v1"

    def __init__(self, api_key: str | None = None, *, min_interval_sec: float = 1.05) -> None:
        self.api_key = api_key or os.getenv("QUANTRAY_FINNHUB_API_KEY") or os.getenv("FINNHUB_API_KEY")
        self._min_interval = min_interval_sec
        self._last_request_at = 0.0

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def download_bars(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        interval: str = "1d",
    ) -> list[Bar]:
        if not self.is_configured:
            return []

        resolution = _RESOLUTION_MAP.get(interval)
        if resolution is None:
            return []

        sym = symbol.upper().lstrip("^")
        start_ts = int(start.replace(tzinfo=timezone.utc).timestamp())
        end_ts = int(end.replace(tzinfo=timezone.utc).timestamp())

        self._throttle()
        params = {
            "symbol": sym,
            "resolution": resolution,
            "from": start_ts,
            "to": end_ts,
            "token": self.api_key,
        }
        with httpx.Client(timeout=30.0) as client:
            response = client.get(f"{self.BASE_URL}/stock/candle", params=params)
            response.raise_for_status()
            payload = response.json()

        if payload.get("s") != "ok":
            logger.warning("Finnhub returned no data for %s: %s", symbol, payload.get("s"))
            return []

        bars: list[Bar] = []
        for ts, o, h, l, c, v in zip(
            payload["t"],
            payload["o"],
            payload["h"],
            payload["l"],
            payload["c"],
            payload["v"],
            strict=True,
        ):
            bars.append(
                Bar(
                    timestamp=datetime.fromtimestamp(ts, tz=timezone.utc).replace(tzinfo=None),
                    symbol=symbol.upper(),
                    open=float(o),
                    high=float(h),
                    low=float(l),
                    close=float(c),
                    volume=float(v),
                )
            )
        return bars

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < self._min_interval:
            time.sleep(self._min_interval - elapsed)
        self._last_request_at = time.monotonic()
