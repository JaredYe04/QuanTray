"""Tests for strategy plugin SDK and built-in strategies."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from quantray.models import Bar, OrderSide, Position
from quantray.strategy.base import StrategyContext
from quantray.strategy.loader import StrategyLoader


def _make_bars(closes: list[float], symbol: str = "TEST") -> list[Bar]:
    start = datetime(2024, 1, 1)
    bars: list[Bar] = []
    for i, close in enumerate(closes):
        bars.append(
            Bar(
                timestamp=start + timedelta(days=i),
                symbol=symbol,
                open=close,
                high=close + 0.5,
                low=close - 0.5,
                close=close,
                volume=1000.0,
            )
        )
    return bars


def test_double_ma_golden_cross_generates_buy():
    """Double MA strategy should emit a buy order on golden cross."""
    loader = StrategyLoader()
    strategy = loader.load("double_ma", params={"fast_period": 3, "slow_period": 5})

    # Flat series with a final spike so fast MA crosses above slow MA on the last bar
    closes = [10.0] * 12 + [15.0]
    bars = _make_bars(closes)
    context = StrategyContext(
        cash=100_000.0,
        positions={},
        data={"TEST": bars},
    )
    strategy.on_init(context)

    orders = strategy.on_bar(context, bars[-1])

    assert len(orders) == 1
    assert orders[0].side == OrderSide.BUY
    assert orders[0].symbol == "TEST"
    assert orders[0].volume > 0


def test_strategy_loader_discovers_all_builtin_strategies():
    """Strategy loader should discover all seven built-in strategies."""
    loader = StrategyLoader()
    strategies = loader.list_strategies()
    names = {meta.name for meta in strategies}

    expected = {
        "double_ma",
        "turtle",
        "momentum",
        "mean_reversion",
        "breakout",
        "vol_target",
        "risk_parity",
    }
    assert names == expected
    assert len(strategies) == 7

    for meta in strategies:
        assert meta.version
        assert meta.description
        assert isinstance(meta.params, dict)


def test_strategy_loader_load_and_reload():
    """Loader should instantiate strategies and support hot reload."""
    loader = StrategyLoader()
    strategy = loader.load("breakout", params={"entry_period": 10, "exit_period": 5})
    assert strategy.params["entry_period"] == 10
    assert strategy.params["exit_period"] == 5

    reloaded = loader.load("breakout")
    assert reloaded.__class__.name == "breakout"


def test_strategy_context_close_position():
    """close_position should sell the full held volume."""
    context = StrategyContext(
        cash=50_000.0,
        positions={
            "TEST": Position(
                symbol="TEST",
                volume=100.0,
                avg_price=10.0,
                updated_at=datetime(2024, 1, 1),
            )
        },
        data={},
    )
    order = context.close_position("TEST")
    assert order is not None
    assert order.side == OrderSide.SELL
    assert order.volume == 100.0

    empty = context.close_position("MISSING")
    assert empty is None


def test_loader_raises_for_unknown_strategy():
    loader = StrategyLoader()
    with pytest.raises(KeyError, match="not found"):
        loader.load("nonexistent_strategy")
