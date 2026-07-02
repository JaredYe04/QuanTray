"""In-memory paper trading fallback when execution module is unavailable."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from quantray.models import (
    AccountInfo,
    AlertEvent,
    Order,
    OrderRequest,
    OrderSide,
    OrderStatus,
    Position,
    StrategyMeta,
    Trade,
)


class PaperBroker:
    """Minimal broker for API development until execution engine is wired."""

    def __init__(self, initial_cash: float = 100_000.0, commission_rate: float = 0.0002) -> None:
        self.cash_balance = initial_cash
        self.commission_rate = commission_rate
        self._orders: dict[str, Order] = {}
        self._trades: list[Trade] = []
        self._positions: dict[str, Position] = {}
        self._alerts: list[AlertEvent] = []
        self._strategies: list[StrategyMeta] = [
            StrategyMeta(
                name="sma_crossover",
                version="0.1.0",
                description="Simple moving average crossover (stub)",
                params={"fast_period": 10, "slow_period": 30},
            ),
            StrategyMeta(
                name="momentum",
                version="0.1.0",
                description="Momentum strategy placeholder",
                params={"lookback": 20},
            ),
        ]

    def get_account(self) -> AccountInfo:
        positions = list(self._positions.values())
        market_value = sum(p.volume * p.avg_price for p in positions)
        return AccountInfo(
            cash_balance=self.cash_balance,
            total_asset=self.cash_balance + market_value,
            positions=positions,
            timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
        )

    def get_positions(self) -> list[Position]:
        return list(self._positions.values())

    def get_order(self, order_id: str) -> Order | None:
        return self._orders.get(order_id)

    def get_orders(self) -> list[Order]:
        return list(self._orders.values())

    def get_trades(self) -> list[Trade]:
        return list(self._trades)

    def get_alerts(self) -> list[AlertEvent]:
        return list(self._alerts)

    def get_strategies(self) -> list[StrategyMeta]:
        return list(self._strategies)

    def submit_order(self, request: OrderRequest) -> Order:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        order_id = request.client_order_id or uuid4().hex
        fill_price = request.price if request.price is not None else self._estimate_price(request.symbol)
        order = Order(
            order_id=order_id,
            symbol=request.symbol.upper(),
            side=request.side,
            type=request.type,
            price=request.price,
            volume=request.volume,
            filled_volume=request.volume,
            status=OrderStatus.FILLED,
            timestamp=now,
            client_order_id=request.client_order_id,
        )
        commission = fill_price * request.volume * self.commission_rate
        self._orders[order_id] = order
        self._apply_fill(order, fill_price, commission)
        return order

    def cancel_order(self, order_id: str) -> Order:
        order = self._orders.get(order_id)
        if order is None:
            raise KeyError(order_id)
        if order.status in {OrderStatus.FILLED, OrderStatus.CANCELLED}:
            return order
        order.status = OrderStatus.CANCELLED
        self._orders[order_id] = order
        return order

    def add_alert(self, alert: AlertEvent) -> None:
        self._alerts.append(alert)

    def _estimate_price(self, symbol: str) -> float:
        position = self._positions.get(symbol.upper())
        if position:
            return position.avg_price
        return 100.0

    def _apply_fill(self, order: Order, fill_price: float, commission: float) -> None:
        symbol = order.symbol
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        notional = fill_price * order.volume

        if order.side == OrderSide.BUY:
            self.cash_balance -= notional + commission
            self._update_position(symbol, order.volume, fill_price, now)
        else:
            self.cash_balance += notional - commission
            self._update_position(symbol, -order.volume, fill_price, now)

        trade = Trade(
            trade_id=uuid4().hex,
            order_id=order.order_id,
            symbol=symbol,
            side=order.side,
            price=fill_price,
            volume=order.volume,
            commission=commission,
            timestamp=now,
        )
        self._trades.append(trade)

    def _update_position(self, symbol: str, delta_volume: float, price: float, now: datetime) -> None:
        existing = self._positions.get(symbol)
        if existing is None:
            if abs(delta_volume) < 1e-9:
                return
            self._positions[symbol] = Position(
                symbol=symbol,
                volume=delta_volume,
                avg_price=price,
                updated_at=now,
            )
            return

        new_volume = existing.volume + delta_volume
        if abs(new_volume) < 1e-9:
            del self._positions[symbol]
            return

        if (existing.volume >= 0 and delta_volume > 0) or (existing.volume <= 0 and delta_volume < 0):
            total_cost = existing.avg_price * abs(existing.volume) + price * abs(delta_volume)
            avg_price = total_cost / abs(new_volume)
        else:
            avg_price = existing.avg_price

        existing.volume = new_volume
        existing.avg_price = avg_price
        existing.updated_at = now
        self._positions[symbol] = existing
