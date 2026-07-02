"""Order execution simulation with slippage and commission."""

from __future__ import annotations

from uuid import uuid4

from quantray.models import Bar, Order, OrderSide, OrderStatus, OrderType, Tick, Trade


class OrderSimulator:
    """Simulates order fills against bar or tick data."""

    def __init__(
        self,
        commission_rate: float = 0.0002,
        slippage_rate: float = 0.001,
        partial_fill: bool = False,
        partial_fill_ratio: float = 0.5,
    ) -> None:
        self.commission_rate = commission_rate
        self.slippage_rate = slippage_rate
        self.partial_fill = partial_fill
        self.partial_fill_ratio = partial_fill_ratio

    def execute_order(
        self,
        order: Order,
        bar: Bar | None = None,
        tick: Tick | None = None,
    ) -> Trade | None:
        if bar is None and tick is None:
            raise ValueError("Either bar or tick must be provided")

        fill_price = self._match_price(order, bar, tick)
        if fill_price is None:
            return None

        fill_volume = self._fill_volume(order)
        if fill_volume <= 0:
            return None

        commission = fill_price * fill_volume * self.commission_rate
        timestamp = bar.timestamp if bar is not None else tick.timestamp  # type: ignore[union-attr]

        order.filled_volume += fill_volume
        order.status = (
            OrderStatus.PARTIAL
            if order.filled_volume < order.volume
            else OrderStatus.FILLED
        )

        return Trade(
            trade_id=str(uuid4()),
            order_id=order.order_id,
            symbol=order.symbol,
            side=order.side,
            price=fill_price,
            volume=fill_volume,
            commission=commission,
            timestamp=timestamp,
        )

    def _fill_volume(self, order: Order) -> float:
        remaining = order.volume - order.filled_volume
        if remaining <= 0:
            return 0.0
        if self.partial_fill:
            return min(remaining, order.volume * self.partial_fill_ratio)
        return remaining

    def _match_price(
        self,
        order: Order,
        bar: Bar | None,
        tick: Tick | None,
    ) -> float | None:
        if order.type == OrderType.MARKET:
            base = bar.open if bar is not None else tick.last_price  # type: ignore[union-attr]
            return self._apply_slippage(base, order.side)

        limit_price = order.price
        if limit_price is None:
            return None

        if bar is not None:
            if order.side == OrderSide.BUY:
                if bar.low > limit_price:
                    return None
                raw = min(limit_price, bar.open)
            else:
                if bar.high < limit_price:
                    return None
                raw = max(limit_price, bar.open)
        else:
            assert tick is not None
            if order.side == OrderSide.BUY:
                if tick.ask_price > limit_price:
                    return None
                raw = limit_price
            else:
                if tick.bid_price < limit_price:
                    return None
                raw = limit_price

        return self._apply_slippage(raw, order.side)

    def _apply_slippage(self, price: float, side: OrderSide) -> float:
        if side == OrderSide.BUY:
            return price * (1.0 + self.slippage_rate)
        return price * (1.0 - self.slippage_rate)
