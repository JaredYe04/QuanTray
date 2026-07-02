"""Turtle trading strategy with Donchian channels and ATR position sizing."""

from __future__ import annotations

from quantray.models import Bar, OrderRequest
from quantray.strategy.base import BaseStrategy, StrategyContext
from quantray.strategy.indicators import atr, donchian_channel


class TurtleStrategy(BaseStrategy):
    name = "turtle"
    version = "1.0.0"
    description = "Turtle trading with Donchian breakout entries and ATR position sizing"
    params = {
        "entry_period": 20,
        "exit_period": 10,
        "atr_period": 20,
        "risk_pct": 0.01,
        "unit_limit": 4,
    }

    def on_init(self, context: StrategyContext) -> None:
        self._entry_period = int(self.params["entry_period"])
        self._exit_period = int(self.params["exit_period"])
        self._atr_period = int(self.params["atr_period"])
        self._risk_pct = float(self.params["risk_pct"])
        self._unit_limit = int(self.params["unit_limit"])

    def on_bar(self, context: StrategyContext, bar: Bar) -> list[OrderRequest]:
        bars = context.data.get(bar.symbol, [])
        min_bars = max(self._entry_period, self._atr_period) + 1
        if len(bars) < min_bars:
            return []

        entry_upper, _, _ = donchian_channel(bars, self._entry_period)
        _, _, exit_lower = donchian_channel(bars, self._exit_period)
        atr_values = atr(bars, self._atr_period)

        if entry_upper[-2] is None or exit_lower[-1] is None or atr_values[-1] is None:
            return []

        position = context.positions.get(bar.symbol)
        has_position = position is not None and position.volume > 0
        current_atr = atr_values[-1]

        # Exit on Donchian low break
        if has_position and bar.close < exit_lower[-1]:
            order = context.close_position(bar.symbol)
            return [order] if order else []

        # Entry on Donchian high break with ATR sizing
        if not has_position and bar.close > entry_upper[-2] and current_atr > 0:
            risk_amount = context.cash * self._risk_pct
            unit_size = risk_amount / current_atr
            max_units = (context.cash * self._unit_limit * self._risk_pct) / (current_atr * bar.close)
            volume = min(unit_size, max_units)
            if volume > 0:
                return [context.buy(bar.symbol, volume=volume)]

        return []
