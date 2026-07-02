"""Base strategy interface and runtime context."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, ClassVar, Optional

from quantray.models import Bar, OrderRequest, OrderSide, OrderType, Position, Tick, Trade


class StrategyContext:
    """Runtime context passed to strategy lifecycle hooks."""

    def __init__(
        self,
        cash: float,
        positions: dict[str, Position],
        data: dict[str, list[Bar]],
    ) -> None:
        self.cash = cash
        self.positions = positions
        self.data = data

    def buy(
        self,
        symbol: str,
        volume: float,
        price: Optional[float] = None,
    ) -> OrderRequest:
        return OrderRequest(
            symbol=symbol,
            side=OrderSide.BUY,
            type=OrderType.LIMIT if price is not None else OrderType.MARKET,
            volume=volume,
            price=price,
        )

    def sell(
        self,
        symbol: str,
        volume: float,
        price: Optional[float] = None,
    ) -> OrderRequest:
        return OrderRequest(
            symbol=symbol,
            side=OrderSide.SELL,
            type=OrderType.LIMIT if price is not None else OrderType.MARKET,
            volume=volume,
            price=price,
        )

    def close_position(self, symbol: str) -> Optional[OrderRequest]:
        position = self.positions.get(symbol)
        if position is None or position.volume <= 0:
            return None
        return self.sell(symbol, position.volume)


class BaseStrategy(ABC):
    """Abstract base class for all QuanTray strategies."""

    name: ClassVar[str] = ""
    version: ClassVar[str] = "1.0.0"
    description: ClassVar[str] = ""
    params: ClassVar[dict[str, Any]] = {}

    def __init__(self, params: Optional[dict[str, Any]] = None) -> None:
        merged = dict(self.__class__.params)
        if params:
            merged.update(params)
        self.params = merged
        self._context: StrategyContext | None = None
        self._queued_orders: list[OrderRequest] = []

    def bind_context(self, context: StrategyContext) -> None:
        self._context = context

    def buy(
        self,
        symbol: str,
        volume: float,
        price: Optional[float] = None,
    ) -> OrderRequest:
        if self._context is None:
            raise RuntimeError("Strategy context is not bound")
        request = self._context.buy(symbol, volume, price)
        self._queued_orders.append(request)
        return request

    def sell(
        self,
        symbol: str,
        volume: float,
        price: Optional[float] = None,
    ) -> OrderRequest:
        if self._context is None:
            raise RuntimeError("Strategy context is not bound")
        request = self._context.sell(symbol, volume, price)
        self._queued_orders.append(request)
        return request

    def drain_order_requests(self) -> list[OrderRequest]:
        queued = list(self._queued_orders)
        self._queued_orders.clear()
        return queued

    @abstractmethod
    def on_init(self, context: StrategyContext) -> None:
        """Called once when the strategy is initialized."""

    def on_bar(self, context: StrategyContext, bar: Bar) -> list[OrderRequest]:
        """Called on each new bar. Return order requests to submit."""
        return []

    def on_tick(self, context: StrategyContext, tick: Tick) -> list[OrderRequest]:
        """Called on each tick update."""
        return []

    def on_order_filled(self, context: StrategyContext, trade: Trade) -> None:
        """Called when an order is filled."""

    def on_stop(self, context: StrategyContext) -> None:
        """Called when the strategy is stopped."""
