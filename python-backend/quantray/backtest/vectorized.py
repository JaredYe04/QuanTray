"""Vectorized backtest engine for fast parameter grid search."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Callable
from uuid import uuid4

import numpy as np
import pandas as pd

from quantray.backtest.metrics import calculate_metrics
from quantray.models import (
    AccountInfo,
    BacktestConfig,
    BacktestResult,
    OrderSide,
    PerformanceMetrics,
    Trade,
)
from quantray.portfolio.manager import PortfolioManager


class VectorizedBacktestEngine:
    """Fast signal-based backtest using pandas/numpy."""

    def run(
        self,
        signals: pd.Series,
        prices: pd.Series,
        config: BacktestConfig,
        timestamps: pd.Series | None = None,
    ) -> BacktestResult:
        aligned = self._align_inputs(signals, prices, timestamps, config)
        returns = aligned["price"].pct_change().fillna(0.0)
        # Next-bar execution: shift signals forward so today's signal trades tomorrow.
        position = aligned["signal"].shift(1).fillna(0.0)
        gross_returns = position * returns

        cost_rate = config.commission_rate + config.slippage_rate
        traded = position.diff().abs().fillna(position.abs())
        net_returns = gross_returns - traded * cost_rate

        equity = (1.0 + net_returns).cumprod() * config.initial_cash
        equity_curve = self._build_equity_curve(aligned["timestamp"], equity, config)
        trades = self._extract_trades(aligned, config)
        metrics = calculate_metrics(equity_curve, trades)

        final_equity = float(equity.iloc[-1]) if len(equity) else config.initial_cash
        final_account = AccountInfo(
            cash_balance=final_equity,
            total_asset=final_equity,
            positions=[],
            timestamp=aligned["timestamp"].iloc[-1] if len(aligned) else config.end,
        )

        vector_config = config.model_copy(update={"mode": "vectorized"})
        return BacktestResult(
            config=vector_config,
            metrics=metrics,
            equity_curve=equity_curve,
            trades=trades,
            final_account=final_account,
        )

    def grid_search(
        self,
        price_frame: pd.DataFrame,
        signal_generators: dict[str, Callable[..., pd.Series]],
        param_grid: list[dict[str, Any]],
        config: BacktestConfig,
    ) -> pd.DataFrame:
        """Evaluate multiple signal parameter sets and return ranked metrics."""
        rows: list[dict[str, Any]] = []
        for params in param_grid:
            for name, generator in signal_generators.items():
                signals = generator(price_frame, **params)
                close = price_frame[config.symbol] if config.symbol in price_frame.columns else price_frame.iloc[:, 0]
                result = self.run(signals, close, config, timestamps=price_frame.index.to_series())
                rows.append(
                    {
                        "generator": name,
                        **params,
                        "total_return": result.metrics.total_return,
                        "sharpe_ratio": result.metrics.sharpe_ratio,
                        "max_drawdown": result.metrics.max_drawdown,
                    }
                )
        return pd.DataFrame(rows).sort_values("sharpe_ratio", ascending=False)

    def _align_inputs(
        self,
        signals: pd.Series,
        prices: pd.Series,
        timestamps: pd.Series | None,
        config: BacktestConfig,
    ) -> pd.DataFrame:
        frame = pd.DataFrame({"signal": signals, "price": prices})
        if timestamps is not None:
            frame["timestamp"] = pd.to_datetime(timestamps.values)
        else:
            frame["timestamp"] = pd.to_datetime(frame.index)

        mask = (frame["timestamp"] >= config.start) & (frame["timestamp"] <= config.end)
        frame = frame.loc[mask].reset_index(drop=True)
        if frame.empty:
            frame = pd.DataFrame(
                {
                    "signal": [0.0],
                    "price": [0.0],
                    "timestamp": [config.start],
                }
            )
        return frame

    def _build_equity_curve(
        self,
        timestamps: pd.Series,
        equity: pd.Series,
        config: BacktestConfig,
    ) -> list[dict[str, Any]]:
        portfolio = PortfolioManager(config.initial_cash)
        curve: list[dict[str, Any]] = []
        mark_prices = {config.symbol: float(equity.iloc[0]) if len(equity) else config.initial_cash}

        for ts, value in zip(timestamps, equity, strict=False):
            mark_prices[config.symbol] = float(value)
            portfolio.cash = float(value)
            portfolio.record_equity(pd.Timestamp(ts).to_pydatetime(), mark_prices, config.symbol)
            curve.append(portfolio.equity_curve[-1])
        return curve

    def _extract_trades(self, aligned: pd.DataFrame, config: BacktestConfig) -> list[Trade]:
        position = aligned["signal"].shift(1).fillna(0.0)
        changes = position.diff().fillna(position)
        trades: list[Trade] = []

        for idx, delta in enumerate(changes):
            if abs(delta) < 1e-12 or idx == 0:
                continue
            side = OrderSide.BUY if delta > 0 else OrderSide.SELL
            price = float(aligned["price"].iloc[idx])
            volume = abs(float(delta))
            commission = price * volume * config.commission_rate
            ts = pd.Timestamp(aligned["timestamp"].iloc[idx]).to_pydatetime()
            trades.append(
                Trade(
                    trade_id=str(uuid4()),
                    order_id=str(uuid4()),
                    symbol=config.symbol,
                    side=side,
                    price=price * (1.0 + config.slippage_rate * (1 if side == OrderSide.BUY else -1)),
                    volume=volume,
                    commission=commission,
                    timestamp=ts,
                )
            )
        return trades
