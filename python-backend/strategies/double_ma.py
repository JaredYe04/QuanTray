"""Double moving average crossover strategy."""

from __future__ import annotations

from quantray.models import Bar, OrderRequest
from quantray.strategy.base import BaseStrategy, StrategyContext
from quantray.strategy.indicators import ma


class DoubleMAStrategy(BaseStrategy):
    name = "double_ma"
    version = "1.0.0"
    description = "Double moving average crossover (golden cross / death cross)"
    params = {"fast_period": 10, "slow_period": 30, "position_pct": 0.95}

    def on_init(self, context: StrategyContext) -> None:
        self._fast_period = int(self.params["fast_period"])
        self._slow_period = int(self.params["slow_period"])
        self._position_pct = float(self.params["position_pct"])

    def on_bar(self, context: StrategyContext, bar: Bar) -> list[OrderRequest]:
        bars = context.data.get(bar.symbol, [])
        if len(bars) < self._slow_period + 1:
            return []

        closes = [b.close for b in bars]
        fast = ma(closes, self._fast_period)
        slow = ma(closes, self._slow_period)

        if fast[-2] is None or slow[-2] is None or fast[-1] is None or slow[-1] is None:
            return []

        position = context.positions.get(bar.symbol)
        has_position = position is not None and position.volume > 0

        # Golden cross: buy
        if fast[-2] <= slow[-2] and fast[-1] > slow[-1] and not has_position:
            budget = context.cash * self._position_pct
            volume = budget / bar.close if bar.close > 0 else 0.0
            if volume > 0:
                return [context.buy(bar.symbol, volume=volume)]

        # Death cross: close
        if fast[-2] >= slow[-2] and fast[-1] < slow[-1] and has_position:
            order = context.close_position(bar.symbol)
            return [order] if order else []

        return []
