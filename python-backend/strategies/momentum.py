"""Cross-sectional momentum strategy."""

from __future__ import annotations

from quantray.models import Bar, OrderRequest
from quantray.strategy.base import BaseStrategy, StrategyContext


class MomentumStrategy(BaseStrategy):
    name = "momentum"
    version = "1.0.0"
    description = "Cross-sectional momentum: hold top N performers by lookback return"
    params = {
        "lookback_period": 60,
        "top_n": 3,
        "rebalance_period": 20,
        "position_pct": 0.9,
    }

    def on_init(self, context: StrategyContext) -> None:
        self._lookback = int(self.params["lookback_period"])
        self._top_n = int(self.params["top_n"])
        self._rebalance_period = int(self.params["rebalance_period"])
        self._position_pct = float(self.params["position_pct"])
        self._bar_count = 0

    def on_bar(self, context: StrategyContext, bar: Bar) -> list[OrderRequest]:
        self._bar_count += 1
        if self._bar_count % self._rebalance_period != 0:
            return []

        returns: list[tuple[str, float]] = []
        for symbol, bars in context.data.items():
            if len(bars) <= self._lookback:
                continue
            past_close = bars[-self._lookback - 1].close
            current_close = bars[-1].close
            if past_close > 0:
                ret = (current_close - past_close) / past_close
                returns.append((symbol, ret))

        if not returns:
            return []

        returns.sort(key=lambda item: item[1], reverse=True)
        selected = {symbol for symbol, _ in returns[: self._top_n]}
        orders: list[OrderRequest] = []

        # Close positions not in top N
        for symbol, position in context.positions.items():
            if position.volume > 0 and symbol not in selected:
                order = context.close_position(symbol)
                if order:
                    orders.append(order)

        if not selected:
            return orders

        allocation = (context.cash * self._position_pct) / len(selected)
        for symbol in selected:
            bars = context.data.get(symbol, [])
            if not bars:
                continue
            price = bars[-1].close
            if price <= 0:
                continue
            target_volume = allocation / price
            position = context.positions.get(symbol)
            current_volume = position.volume if position else 0.0
            delta = target_volume - current_volume
            if delta > 0:
                orders.append(context.buy(symbol, volume=delta))
            elif delta < 0:
                orders.append(context.sell(symbol, volume=abs(delta)))

        return orders
