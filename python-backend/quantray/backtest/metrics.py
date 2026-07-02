"""Performance metrics for backtest results."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import numpy as np

from quantray.models import PerformanceMetrics, Trade


def calculate_metrics(
    equity_curve: list[dict[str, Any]],
    trades: list[Trade],
) -> PerformanceMetrics:
    """Compute standard performance statistics from equity and trade history."""
    if not equity_curve:
        return PerformanceMetrics(
            total_return=0.0,
            annual_return=0.0,
            sharpe_ratio=0.0,
            max_drawdown=0.0,
            win_rate=0.0,
            total_trades=len(trades),
            profit_factor=0.0,
        )

    equities = np.array([float(point["equity"]) for point in equity_curve], dtype=float)
    initial = equities[0]
    final = equities[-1]
    total_return = (final / initial - 1.0) if initial > 0 else 0.0

    timestamps = [_parse_timestamp(point["timestamp"]) for point in equity_curve]
    years = _years_between(timestamps[0], timestamps[-1])
    annual_return = (1.0 + total_return) ** (1.0 / years) - 1.0 if years > 0 else total_return

    returns = np.diff(equities) / equities[:-1]
    returns = returns[np.isfinite(returns)]
    sharpe_ratio = _sharpe_ratio(returns, years, len(equity_curve))

    max_drawdown = _max_drawdown(equities)
    win_rate, profit_factor = _trade_stats(trades)

    return PerformanceMetrics(
        total_return=total_return,
        annual_return=annual_return,
        sharpe_ratio=sharpe_ratio,
        max_drawdown=max_drawdown,
        win_rate=win_rate,
        total_trades=len(trades),
        profit_factor=profit_factor,
    )


def _parse_timestamp(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value))


def _years_between(start: datetime, end: datetime) -> float:
    delta_days = max((end - start).total_seconds() / 86400.0, 1.0)
    return delta_days / 365.25


def _sharpe_ratio(returns: np.ndarray, years: float, n_points: int) -> float:
    if returns.size == 0:
        return 0.0
    std = float(np.std(returns, ddof=1)) if returns.size > 1 else 0.0
    if std == 0.0:
        return 0.0
    periods_per_year = max(n_points / max(years, 1e-9), 1.0)
    return float(np.mean(returns) / std * np.sqrt(periods_per_year))


def _max_drawdown(equities: np.ndarray) -> float:
    if equities.size == 0:
        return 0.0
    running_max = np.maximum.accumulate(equities)
    drawdowns = (equities - running_max) / running_max
    return float(abs(np.min(drawdowns)))


def _trade_stats(trades: list[Trade]) -> tuple[float, float]:
    if not trades:
        return 0.0, 0.0

    pnls: list[float] = []
    for trade in trades:
        sign = 1.0 if trade.side.value == "sell" else -1.0
        pnls.append(sign * trade.price * trade.volume - trade.commission)

    wins = [p for p in pnls if p > 0]
    losses = [abs(p) for p in pnls if p < 0]
    win_rate = len(wins) / len(pnls) if pnls else 0.0

    gross_profit = sum(wins)
    gross_loss = sum(losses)
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else (gross_profit if gross_profit > 0 else 0.0)

    return win_rate, profit_factor
