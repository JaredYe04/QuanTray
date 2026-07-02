"""Local paper-trading broker with simulated fills."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Optional

from quantray.execution.broker.base import BaseBrokerAdapter
from quantray.models import (
    AccountInfo,
    Order,
    OrderRequest,
    OrderSide,
    OrderStatus,
    OrderType,
    Position,
    Tick,
    Trade,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MockBrokerAdapter(BaseBrokerAdapter):
    """In-memory paper broker that fills market orders immediately."""

    name = "mock"

    def __init__(
        self,
        initial_cash: float = 100_000.0,
        commission_rate: float = 0.0002,
        slippage_rate: float = 0.001,
    ) -> None:
        self.initial_cash = initial_cash
        self.commission_rate = commission_rate
        self.slippage_rate = slippage_rate
        self._cash = initial_cash
        self._orders: dict[str, Order] = {}
        self._positions: dict[str, Position] = {}
        self._prices: dict[str, float] = {}
        self._trades: list[Trade] = []
        self._subscriptions: dict[str, list[Callable[[Tick], None]]] = {}

    def set_price(self, symbol: str, price: float) -> None:
        """Set the reference price used for fills and mark-to-market."""
        self._prices[symbol] = price
        self._emit_tick(symbol, price)

    def get_trades(self) -> list[Trade]:
        return list(self._trades)

    def place_order(self, order: OrderRequest) -> Order:
        order_id = str(uuid.uuid4())
        now = _utcnow()
        broker_order = Order(
            order_id=order_id,
            symbol=order.symbol,
            side=order.side,
            type=order.type,
            price=order.price,
            volume=order.volume,
            filled_volume=0.0,
            status=OrderStatus.SUBMITTED,
            timestamp=now,
            client_order_id=order.client_order_id,
        )
        self._orders[order_id] = broker_order

        if order.type == OrderType.MARKET:
            self._fill_order(broker_order)
        elif order.price is not None:
            ref = self._prices.get(order.symbol, order.price)
            if self._should_fill_limit(order, ref):
                self._fill_order(broker_order, fill_price=order.price)
            else:
                broker_order.status = OrderStatus.SUBMITTED

        return broker_order

    def cancel_order(self, order_id: str) -> Order:
        order = self._orders[order_id]
        if order.status in (OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED):
            return order
        order.status = OrderStatus.CANCELLED
        return order

    def get_order(self, order_id: str) -> Optional[Order]:
        return self._orders.get(order_id)

    def get_positions(self) -> list[Position]:
        return list(self._positions.values())

    def get_account(self) -> AccountInfo:
        now = _utcnow()
        positions: list[Position] = []
        positions_value = 0.0
        for pos in self._positions.values():
            mark = self._prices.get(pos.symbol, pos.avg_price)
            unrealized = (mark - pos.avg_price) * pos.volume if pos.volume else 0.0
            positions.append(
                Position(
                    symbol=pos.symbol,
                    volume=pos.volume,
                    avg_price=pos.avg_price,
                    pnl=unrealized,
                    realized_pnl=pos.realized_pnl,
                    updated_at=pos.updated_at,
                )
            )
            positions_value += pos.volume * mark
        return AccountInfo(
            cash_balance=self._cash,
            total_asset=self._cash + positions_value,
            positions=positions,
            timestamp=now,
        )

    def restore_state(
        self,
        *,
        cash: float,
        positions: list[Position],
        trades: list[Trade] | None = None,
        prices: dict[str, float] | None = None,
        initial_cash: float | None = None,
    ) -> None:
        self._cash = cash
        self._positions = {p.symbol: p.model_copy(deep=True) for p in positions}
        self._trades = list(trades or [])
        self._orders = {}
        if prices:
            self._prices.update(prices)
        if initial_cash is not None:
            self.initial_cash = initial_cash

    def export_trades(self) -> list[Trade]:
        return list(self._trades)

    def subscribe_market_data(
        self,
        symbols: list[str],
        callback: Callable[[Tick], None],
    ) -> None:
        for symbol in symbols:
            self._subscriptions.setdefault(symbol, []).append(callback)
            if symbol in self._prices:
                self._emit_tick(symbol, self._prices[symbol], callback)

    def _should_fill_limit(self, order: OrderRequest, ref_price: float) -> bool:
        if order.price is None:
            return False
        if order.side == OrderSide.BUY:
            return ref_price <= order.price
        return ref_price >= order.price

    def _fill_order(self, order: Order, fill_price: Optional[float] = None) -> None:
        ref = self._prices.get(order.symbol)
        if fill_price is None:
            if ref is None:
                order.status = OrderStatus.REJECTED
                return
            slippage = ref * self.slippage_rate
            fill_price = ref + slippage if order.side == OrderSide.BUY else ref - slippage

        notional = fill_price * order.volume
        commission = notional * self.commission_rate

        if order.side == OrderSide.BUY and self._cash < notional + commission:
            order.status = OrderStatus.REJECTED
            return

        if order.side == OrderSide.SELL:
            position = self._positions.get(order.symbol)
            if position is None or position.volume < order.volume:
                order.status = OrderStatus.REJECTED
                return

        now = _utcnow()
        trade = Trade(
            trade_id=str(uuid.uuid4()),
            order_id=order.order_id,
            symbol=order.symbol,
            side=order.side,
            price=fill_price,
            volume=order.volume,
            commission=commission,
            timestamp=now,
        )
        self._trades.append(trade)

        if order.side == OrderSide.BUY:
            self._cash -= notional + commission
            self._add_position(order.symbol, order.volume, fill_price, now)
        else:
            self._cash += notional - commission
            self._reduce_position(order.symbol, order.volume, fill_price, now)

        order.filled_volume = order.volume
        order.status = OrderStatus.FILLED
        order.price = fill_price

    def _add_position(self, symbol: str, volume: float, price: float, timestamp: datetime) -> None:
        existing = self._positions.get(symbol)
        if existing is None:
            self._positions[symbol] = Position(
                symbol=symbol,
                volume=volume,
                avg_price=price,
                updated_at=timestamp,
            )
            return
        total_volume = existing.volume + volume
        existing.avg_price = (existing.avg_price * existing.volume + price * volume) / total_volume
        existing.volume = total_volume
        existing.updated_at = timestamp

    def _reduce_position(
        self, symbol: str, volume: float, price: float, timestamp: datetime
    ) -> None:
        existing = self._positions.get(symbol)
        if existing is None:
            return
        realized = (price - existing.avg_price) * volume
        existing.realized_pnl += realized
        existing.volume -= volume
        existing.updated_at = timestamp
        if existing.volume <= 1e-12:
            self._positions.pop(symbol, None)

    def _emit_tick(
        self,
        symbol: str,
        price: float,
        callback: Optional[Callable[[Tick], None]] = None,
    ) -> None:
        tick = Tick(
            timestamp=_utcnow(),
            symbol=symbol,
            last_price=price,
            bid_price=price * 0.9999,
            ask_price=price * 1.0001,
            last_volume=0.0,
        )
        callbacks = [callback] if callback else self._subscriptions.get(symbol, [])
        for cb in callbacks:
            cb(tick)
