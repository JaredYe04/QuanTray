"""Donchian channel breakout strategy."""

from __future__ import annotations

from quantray.models import Bar, OrderRequest
from quantray.strategy.base import BaseStrategy, StrategyContext
from quantray.strategy.indicators import donchian_channel


class BreakoutStrategy(BaseStrategy):
    name = "breakout"
    version = "1.0.0"
    description = "Donchian channel breakout with separate entry/exit periods (N/M day)"
    params = {
        "entry_period": 20,
        "exit_period": 10,
        "position_pct": 0.95,
    }

    def on_init(self, context: StrategyContext) -> None:
        self._entry_period = int(self.params["entry_period"])
        self._exit_period = int(self.params["exit_period"])
        self._position_pct = float(self.params["position_pct"])

    def on_bar(self, context: StrategyContext, bar: Bar) -> list[OrderRequest]:
        bars = context.data.get(bar.symbol, [])
        if len(bars) < self._entry_period + 1:
            return []

        entry_upper, _, _ = donchian_channel(bars, self._entry_period)
        _, _, exit_lower = donchian_channel(bars, self._exit_period)

        if entry_upper[-2] is None or exit_lower[-1] is None:
            return []

        position = context.positions.get(bar.symbol)
        has_position = position is not None and position.volume > 0

        # Exit on break below exit-period low
        if has_position and bar.close < exit_lower[-1]:
            order = context.close_position(bar.symbol)
            return [order] if order else []

        # Entry on break above entry-period high
        if not has_position and bar.close > entry_upper[-2]:
            budget = context.cash * self._position_pct
            volume = budget / bar.close if bar.close > 0 else 0.0
            if volume > 0:
                return [context.buy(bar.symbol, volume=volume)]

        return []
