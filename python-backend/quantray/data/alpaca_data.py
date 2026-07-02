"""Alpaca Market Data REST client."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import httpx

from quantray.models import Bar

logger = logging.getLogger(__name__)

ALPACA_DATA_BASE = "https://data.alpaca.markets"

INTERVAL_TO_ALPACA: dict[str, str] = {
    "1m": "1Min",
    "5m": "5Min",
    "1d": "1Day",
    "1wk": "1Week",
    "1mo": "1Month",
}


@dataclass
class MarketQuote:
    symbol: str
    last: float
    bid: float
    ask: float
    volume: float
    timestamp: datetime
    source: str = "alpaca"


class AlpacaDataClient:
    """Thin wrapper around Alpaca Market Data v2 REST API."""

    def __init__(
        self,
        api_key: str | None = None,
        api_secret: str | None = None,
        base_url: str = ALPACA_DATA_BASE,
        timeout: float = 30.0,
    ) -> None:
        self.api_key = api_key or os.getenv("ALPACA_API_KEY")
        self.api_secret = api_secret or os.getenv("ALPACA_API_SECRET")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_secret)

    def _headers(self) -> dict[str, str]:
        return {
            "APCA-API-KEY-ID": self.api_key or "",
            "APCA-API-SECRET-KEY": self.api_secret or "",
        }

    def _alpaca_symbol(self, symbol: str) -> str | None:
        """Alpaca stocks API does not support Yahoo-style index tickers."""
        symbol = symbol.upper()
        if symbol.startswith("^"):
            return None
        return symbol

    def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        if not self.is_configured:
            raise RuntimeError("Alpaca API credentials not configured")
        url = f"{self.base_url}{path}"
        with httpx.Client(timeout=self.timeout) as client:
            response = client.request(method, url, headers=self._headers(), **kwargs)
            response.raise_for_status()
            return response.json()

    @staticmethod
    def _parse_timestamp(value: str) -> datetime:
        ts = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if ts.tzinfo is not None:
            return ts.astimezone(timezone.utc).replace(tzinfo=None)
        return ts

    def get_bars(
        self,
        symbol: str,
        interval: str,
        start: datetime,
        end: datetime,
        *,
        limit: int = 10_000,
    ) -> list[Bar]:
        alpaca_symbol = self._alpaca_symbol(symbol)
        if alpaca_symbol is None:
            return []
        timeframe = INTERVAL_TO_ALPACA.get(interval)
        if timeframe is None:
            raise ValueError(f"Unsupported interval for Alpaca: {interval}")

        params = {
            "timeframe": timeframe,
            "start": start.replace(tzinfo=None).isoformat() + "Z",
            "end": end.replace(tzinfo=None).isoformat() + "Z",
            "limit": limit,
            "adjustment": "raw",
            "feed": "iex",
        }
        payload = self._request("GET", f"/v2/stocks/{alpaca_symbol}/bars", params=params)
        raw_bars = payload.get("bars") or []
        bars: list[Bar] = []
        for item in raw_bars:
            bars.append(
                Bar(
                    timestamp=self._parse_timestamp(item["t"]),
                    symbol=symbol.upper(),
                    open=float(item["o"]),
                    high=float(item["h"]),
                    low=float(item["l"]),
                    close=float(item["c"]),
                    volume=float(item.get("v", 0)),
                )
            )
        return bars

    def get_latest_quote(self, symbol: str) -> MarketQuote | None:
        alpaca_symbol = self._alpaca_symbol(symbol)
        if alpaca_symbol is None:
            return None
        try:
            payload = self._request("GET", f"/v2/stocks/{alpaca_symbol}/quotes/latest")
        except httpx.HTTPError as exc:
            logger.warning("Alpaca latest quote failed for %s: %s", symbol, exc)
            return None
        quote = payload.get("quote")
        if not quote:
            return None
        bid = float(quote.get("bp") or 0)
        ask = float(quote.get("ap") or 0)
        last = (bid + ask) / 2 if bid and ask else bid or ask
        return MarketQuote(
            symbol=symbol.upper(),
            last=last,
            bid=bid,
            ask=ask,
            volume=0.0,
            timestamp=self._parse_timestamp(quote["t"]),
            source="alpaca",
        )

    def get_snapshot(self, symbol: str) -> MarketQuote | None:
        alpaca_symbol = self._alpaca_symbol(symbol)
        if alpaca_symbol is None:
            return None
        try:
            payload = self._request(
                "GET",
                "/v2/stocks/snapshots",
                params={"symbols": alpaca_symbol},
            )
        except httpx.HTTPError as exc:
            logger.warning("Alpaca snapshot failed for %s: %s", symbol, exc)
            return None
        snap = payload.get(alpaca_symbol) or payload.get("snapshots", {}).get(alpaca_symbol)
        if not snap:
            return None

        latest_trade = snap.get("latestTrade") or {}
        latest_quote = snap.get("latestQuote") or {}
        daily_bar = snap.get("dailyBar") or {}

        bid = float(latest_quote.get("bp") or 0)
        ask = float(latest_quote.get("ap") or 0)
        last = float(latest_trade.get("p") or 0)
        if not last:
            last = (bid + ask) / 2 if bid and ask else bid or ask

        ts_raw = (
            latest_trade.get("t")
            or latest_quote.get("t")
            or daily_bar.get("t")
        )
        if not ts_raw:
            return None

        volume = float(daily_bar.get("v") or latest_trade.get("s") or 0)
        return MarketQuote(
            symbol=symbol.upper(),
            last=last,
            bid=bid,
            ask=ask,
            volume=volume,
            timestamp=self._parse_timestamp(ts_raw),
            source="alpaca",
        )
