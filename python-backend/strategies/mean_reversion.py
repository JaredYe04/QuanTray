"""Bollinger band mean reversion strategy."""

from __future__ import annotations

from quantray.models import Bar, OrderRequest
from quantray.strategy.base import BaseStrategy, StrategyContext
from quantray.strategy.indicators import bollinger_bands


class MeanReversionStrategy(BaseStrategy):
    name = "mean_reversion"
    version = "1.0.0"
    description = "Mean reversion using Bollinger band extremes"
    params = {
        "period": 20,
        "std_dev": 2.0,
        "position_pct": 0.95,
    }

    def on_init(self, context: StrategyContext) -> None:
        self._period = int(self.params["period"])
        self._std_dev = float(self.params["std_dev"])
        self._position_pct = float(self.params["position_pct"])

    def on_bar(self, context: StrategyContext, bar: Bar) -> list[OrderRequest]:
        bars = context.data.get(bar.symbol, [])
        if len(bars) < self._period:
            return []

        closes = [b.close for b in bars]
        middle, upper, lower = bollinger_bands(closes, self._period, self._std_dev)

        if lower[-1] is None or upper[-1] is None or middle[-1] is None:
            return []

        position = context.positions.get(bar.symbol)
        has_position = position is not None and position.volume > 0

        # Buy when price touches lower band (oversold)
        if bar.close <= lower[-1] and not has_position:
            budget = context.cash * self._position_pct
            volume = budget / bar.close if bar.close > 0 else 0.0
            if volume > 0:
                return [context.buy(bar.symbol, volume=volume)]

        # Sell when price reverts to middle band or hits upper band
        if has_position and (bar.close >= middle[-1] or bar.close >= upper[-1]):
            order = context.close_position(bar.symbol)
            return [order] if order else []

        return []
