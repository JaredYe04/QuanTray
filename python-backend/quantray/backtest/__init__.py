"""Backtesting engines and utilities for QuanTray."""

from quantray.backtest.engine import EventDrivenBacktestEngine
from quantray.backtest.metrics import calculate_metrics
from quantray.backtest.simulator import OrderSimulator
from quantray.backtest.vectorized import VectorizedBacktestEngine

__all__ = [
    "EventDrivenBacktestEngine",
    "VectorizedBacktestEngine",
    "OrderSimulator",
    "calculate_metrics",
]
