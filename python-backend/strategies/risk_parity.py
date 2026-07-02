"""Risk parity multi-asset allocation strategy."""

from __future__ import annotations

import math

from quantray.models import Bar, OrderRequest
from quantray.strategy.base import BaseStrategy, StrategyContext


class RiskParityStrategy(BaseStrategy):
    name = "risk_parity"
    version = "1.0.0"
    description = "Risk parity allocation: equal risk contribution across assets"
    params = {
        "lookback_period": 60,
        "rebalance_period": 20,
        "position_pct": 0.95,
    }

    def on_init(self, context: StrategyContext) -> None:
        self._lookback = int(self.params["lookback_period"])
        self._rebalance_period = int(self.params["rebalance_period"])
        self._position_pct = float(self.params["position_pct"])
        self._bar_count = 0

    def _realized_volatility(self, bars: list[Bar]) -> float | None:
        if len(bars) <= self._lookback:
            return None
        closes = [b.close for b in bars[-self._lookback - 1 :]]
        log_returns = [
            math.log(closes[i] / closes[i - 1])
            for i in range(1, len(closes))
            if closes[i - 1] > 0
        ]
        if len(log_returns) < 2:
            return None
        mean_return = sum(log_returns) / len(log_returns)
        variance = sum((r - mean_return) ** 2 for r in log_returns) / (len(log_returns) - 1)
        return math.sqrt(variance) * math.sqrt(252)

    def on_bar(self, context: StrategyContext, bar: Bar) -> list[OrderRequest]:
        self._bar_count += 1
        if self._bar_count % self._rebalance_period != 0:
            return []

        volatilities: dict[str, float] = {}
        for symbol, bars in context.data.items():
            vol = self._realized_volatility(bars)
            if vol is not None and vol > 0:
                volatilities[symbol] = vol

        if not volatilities:
            return []

        # Inverse-volatility weights for equal risk contribution
        inv_vols = {symbol: 1.0 / vol for symbol, vol in volatilities.items()}
        total_inv = sum(inv_vols.values())
        weights = {symbol: inv_vol / total_inv for symbol, inv_vol in inv_vols.items()}

        total_budget = context.cash * self._position_pct
        orders: list[OrderRequest] = []

        for symbol, weight in weights.items():
            bars = context.data.get(symbol, [])
            if not bars:
                continue
            price = bars[-1].close
            if price <= 0:
                continue
            target_volume = (total_budget * weight) / price
            position = context.positions.get(symbol)
            current_volume = position.volume if position else 0.0
            delta = target_volume - current_volume
            if abs(delta) < 1e-6:
                continue
            if delta > 0:
                orders.append(context.buy(symbol, volume=delta))
            else:
                orders.append(context.sell(symbol, volume=abs(delta)))

        # Close positions for symbols no longer in the universe
        for symbol, position in context.positions.items():
            if position.volume > 0 and symbol not in weights:
                order = context.close_position(symbol)
                if order:
                    orders.append(order)

        return orders
