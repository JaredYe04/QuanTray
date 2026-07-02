"""Interactive Brokers adapter stub with optional ib_insync support."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Optional

from quantray.execution.broker.base import BaseBrokerAdapter
from quantray.execution.broker.mock import MockBrokerAdapter
from quantray.models import (
    AccountInfo,
    Order,
    OrderRequest,
    OrderSide,
    OrderStatus,
    OrderType,
    Position,
    Tick,
)

try:
    from ib_insync import IB, LimitOrder, MarketOrder, Stock  # type: ignore[import-untyped]

    _HAS_IB_INSYNC = True
except ImportError:
    _HAS_IB_INSYNC = False


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class IBKRBrokerAdapter(BaseBrokerAdapter):
    """IBKR integration; falls back to mock paper trading when ib_insync is unavailable."""

    name = "ibkr"

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 7497,
        client_id: int = 1,
        initial_cash: float = 100_000.0,
    ) -> None:
        self.host = host
        self.port = port
        self.client_id = client_id
        self._mock = MockBrokerAdapter(initial_cash=initial_cash)
        self._ib: Optional[IB] = None
        self._connected = False
        self._order_map: dict[str, str] = {}
        self._tick_callbacks: list[Callable[[Tick], None]] = []

        if _HAS_IB_INSYNC:
            self._ib = IB()

    @property
    def uses_mock(self) -> bool:
        return not _HAS_IB_INSYNC or not self._connected

    def connect(self) -> None:
        if self._ib is None:
            return
        if not self._ib.isConnected():
            self._ib.connect(self.host, self.port, clientId=self.client_id)
        self._connected = self._ib.isConnected()

    def disconnect(self) -> None:
        if self._ib is not None and self._ib.isConnected():
            self._ib.disconnect()
        self._connected = False

    def place_order(self, order: OrderRequest) -> Order:
        if self.uses_mock:
            return self._mock.place_order(order)

        assert self._ib is not None
        contract = Stock(order.symbol, "SMART", "USD")
        ib_order = (
            LimitOrder(order.side.value.upper(), order.volume, order.price)
            if order.type == OrderType.LIMIT and order.price is not None
            else MarketOrder(order.side.value.upper(), order.volume)
        )
        trade = self._ib.placeOrder(contract, ib_order)
        order_id = str(uuid.uuid4())
        self._order_map[order_id] = str(trade.order.orderId)
        return Order(
            order_id=order_id,
            symbol=order.symbol,
            side=order.side,
            type=order.type,
            price=order.price,
            volume=order.volume,
            filled_volume=0.0,
            status=OrderStatus.SUBMITTED,
            timestamp=_utcnow(),
            exchange_id=str(trade.order.orderId),
            client_order_id=order.client_order_id,
        )

    def cancel_order(self, order_id: str) -> Order:
        if self.uses_mock:
            return self._mock.cancel_order(order_id)

        existing = self.get_order(order_id)
        if existing is None:
            raise KeyError(order_id)
        assert self._ib is not None
        ib_order_id = int(self._order_map.get(order_id, order_id))
        for trade in self._ib.openTrades():
            if trade.order.orderId == ib_order_id:
                self._ib.cancelOrder(trade.order)
                break
        existing.status = OrderStatus.CANCELLED
        return existing

    def get_order(self, order_id: str) -> Optional[Order]:
        if self.uses_mock:
            return self._mock.get_order(order_id)

        assert self._ib is not None
        ib_order_id = int(self._order_map.get(order_id, order_id))
        for trade in self._ib.trades():
            if trade.order.orderId == ib_order_id:
                filled = float(trade.orderStatus.filled)
                status = OrderStatus.FILLED if filled >= trade.order.totalQuantity else OrderStatus.SUBMITTED
                return Order(
                    order_id=order_id,
                    symbol=trade.contract.symbol,
                    side=OrderSide.BUY if trade.order.action == "BUY" else OrderSide.SELL,
                    type=OrderType.LIMIT if trade.order.orderType == "LMT" else OrderType.MARKET,
                    price=getattr(trade.order, "lmtPrice", None),
                    volume=float(trade.order.totalQuantity),
                    filled_volume=filled,
                    status=status,
                    timestamp=_utcnow(),
                    exchange_id=str(trade.order.orderId),
                )
        return None

    def get_positions(self) -> list[Position]:
        if self.uses_mock:
            return self._mock.get_positions()

        assert self._ib is not None
        now = _utcnow()
        positions: list[Position] = []
        for item in self._ib.positions():
            positions.append(
                Position(
                    symbol=item.contract.symbol,
                    volume=float(item.position),
                    avg_price=float(item.avgCost),
                    updated_at=now,
                )
            )
        return positions

    def get_account(self) -> AccountInfo:
        if self.uses_mock:
            return self._mock.get_account()

        assert self._ib is not None
        summary = {item.tag: item.value for item in self._ib.accountSummary()}
        cash = float(summary.get("TotalCashValue", 0.0))
        equity = float(summary.get("NetLiquidation", cash))
        return AccountInfo(
            cash_balance=cash,
            total_asset=equity,
            positions=self.get_positions(),
            timestamp=_utcnow(),
        )

    def subscribe_market_data(
        self,
        symbols: list[str],
        callback: Callable[[Tick], None],
    ) -> None:
        if self.uses_mock:
            self._mock.subscribe_market_data(symbols, callback)
            return

        self._tick_callbacks.append(callback)
        _ = symbols

    def set_price(self, symbol: str, price: float) -> None:
        """Delegate to mock fallback for paper pricing."""
        self._mock.set_price(symbol, price)
