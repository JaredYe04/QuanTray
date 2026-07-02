"""Simulated real-time market data feed."""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from quantray.models import Bar, Tick

logger = logging.getLogger(__name__)

TickCallback = Callable[[Tick], Awaitable[None] | None]
BarCallback = Callable[[Bar], Awaitable[None] | None]


class MarketDataFeed:
    """Generates simulated ticks from historical bars for subscribers."""

    def __init__(self, tick_interval_seconds: float = 1.0) -> None:
        self.tick_interval_seconds = tick_interval_seconds
        self._tick_subscribers: dict[str, set[TickCallback]] = defaultdict(set)
        self._bar_subscribers: dict[str, set[BarCallback]] = defaultdict(set)
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._running_symbols: set[str] = set()

    def subscribe(self, symbol: str, callback: TickCallback) -> str:
        symbol = symbol.upper()
        self._tick_subscribers[symbol].add(callback)
        return f"tick-{symbol}-{uuid4().hex[:8]}"

    def subscribe_bars(self, symbol: str, callback: BarCallback) -> str:
        symbol = symbol.upper()
        self._bar_subscribers[symbol].add(callback)
        return f"bar-{symbol}-{uuid4().hex[:8]}"

    def unsubscribe(self, symbol: str, callback: TickCallback) -> None:
        symbol = symbol.upper()
        subs = self._tick_subscribers.get(symbol)
        if subs and callback in subs:
            subs.remove(callback)
            if not subs:
                self._tick_subscribers.pop(symbol, None)

    def unsubscribe_bars(self, symbol: str, callback: BarCallback) -> None:
        symbol = symbol.upper()
        subs = self._bar_subscribers.get(symbol)
        if subs and callback in subs:
            subs.remove(callback)
            if not subs:
                self._bar_subscribers.pop(symbol, None)

    async def start_symbol(self, symbol: str, bars: list[Bar]) -> None:
        symbol = symbol.upper()
        if symbol in self._running_symbols:
            return
        self._running_symbols.add(symbol)
        self._tasks[symbol] = asyncio.create_task(self._run_feed(symbol, bars))

    async def stop_symbol(self, symbol: str) -> None:
        symbol = symbol.upper()
        task = self._tasks.pop(symbol, None)
        if task:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        self._running_symbols.discard(symbol)

    async def stop_all(self) -> None:
        for symbol in list(self._running_symbols):
            await self.stop_symbol(symbol)

    async def _run_feed(self, symbol: str, bars: list[Bar]) -> None:
        if not bars:
            logger.warning("No bars available for feed on %s", symbol)
            return
        try:
            while True:
                for bar in bars:
                    tick = self._bar_to_tick(bar)
                    await self._emit_tick(symbol, tick)
                    bar_callbacks = list(self._bar_subscribers.get(symbol, ()))
                    for callback in bar_callbacks:
                        await self._invoke(callback, bar)
                    await asyncio.sleep(self.tick_interval_seconds)
        except asyncio.CancelledError:
            logger.debug("Feed cancelled for %s", symbol)

    async def _emit_tick(self, symbol: str, tick: Tick) -> None:
        callbacks = list(self._tick_subscribers.get(symbol, ()))
        for callback in callbacks:
            await self._invoke(callback, tick)

    @staticmethod
    async def _invoke(callback: Callable[..., Any], payload: Any) -> None:
        result = callback(payload)
        if asyncio.iscoroutine(result):
            await result

    @staticmethod
    def _bar_to_tick(bar: Bar) -> Tick:
        spread = max(bar.close * 0.0001, 0.01)
        bid = bar.close - spread / 2
        ask = bar.close + spread / 2
        return Tick(
            timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
            symbol=bar.symbol,
            last_price=bar.close,
            bid_price=round(bid, 4),
            ask_price=round(ask, 4),
            last_volume=max(bar.volume / 100.0, 1.0),
            bid_size=100.0,
            ask_size=100.0,
        )

    def subscriber_count(self, symbol: str) -> int:
        symbol = symbol.upper()
        return len(self._tick_subscribers.get(symbol, ()))
