"""Volatility targeting position sizing strategy."""

from __future__ import annotations

import math

from quantray.models import Bar, OrderRequest
from quantray.strategy.base import BaseStrategy, StrategyContext


class VolTargetStrategy(BaseStrategy):
    name = "vol_target"
    version = "1.0.0"
    description = "Volatility targeting: scale position size to hit a target annualized vol"
    params = {
        "target_vol": 0.15,
        "lookback_period": 20,
        "rebalance_period": 5,
        "max_leverage": 1.0,
    }

    def on_init(self, context: StrategyContext) -> None:
        self._target_vol = float(self.params["target_vol"])
        self._lookback = int(self.params["lookback_period"])
        self._rebalance_period = int(self.params["rebalance_period"])
        self._max_leverage = float(self.params["max_leverage"])
        self._bar_count = 0

    def on_bar(self, context: StrategyContext, bar: Bar) -> list[OrderRequest]:
        self._bar_count += 1
        if self._bar_count % self._rebalance_period != 0:
            return []

        bars = context.data.get(bar.symbol, [])
        if len(bars) <= self._lookback:
            return []

        closes = [b.close for b in bars[-self._lookback - 1 :]]
        log_returns = [
            math.log(closes[i] / closes[i - 1])
            for i in range(1, len(closes))
            if closes[i - 1] > 0
        ]
        if len(log_returns) < 2:
            return []

        mean_return = sum(log_returns) / len(log_returns)
        variance = sum((r - mean_return) ** 2 for r in log_returns) / (len(log_returns) - 1)
        realized_vol = math.sqrt(variance) * math.sqrt(252)
        if realized_vol <= 0:
            return []

        leverage = min(self._target_vol / realized_vol, self._max_leverage)
        target_value = context.cash * leverage
        target_volume = target_value / bar.close if bar.close > 0 else 0.0

        position = context.positions.get(bar.symbol)
        current_volume = position.volume if position else 0.0
        delta = target_volume - current_volume

        if abs(delta) < 1e-6:
            return []
        if delta > 0:
            return [context.buy(bar.symbol, volume=delta)]
        return [context.sell(bar.symbol, volume=abs(delta))]
