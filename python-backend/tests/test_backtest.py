"""Backtest engine tests."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from quantray.backtest.engine import EventDrivenBacktestEngine
from quantray.backtest.simulator import OrderSimulator
from quantray.models import BacktestConfig, Bar, Order, OrderSide, OrderStatus, OrderType
from quantray.strategy.base import BaseStrategy, StrategyContext


def _make_bars(
    symbol: str,
    prices: list[float],
    start: datetime | None = None,
) -> list[Bar]:
    start = start or datetime(2024, 1, 1)
    bars: list[Bar] = []
    for index, close in enumerate(prices):
        ts = start + timedelta(days=index)
        bars.append(
            Bar(
                timestamp=ts,
                symbol=symbol,
                open=close,
                high=close * 1.01,
                low=close * 0.99,
                close=close,
                volume=1_000.0,
            )
        )
    return bars


class BuyHoldStrategy(BaseStrategy):
    def __init__(self, symbol: str) -> None:
        super().__init__()
        self.symbol = symbol
        self._entered = False

    def on_init(self, context: StrategyContext) -> None:
        return

    def on_bar(self, context: StrategyContext, bar: Bar) -> list:
        if self._entered:
            return []
        self._entered = True
        return [context.buy(self.symbol, volume=100.0)]


class BuyOnFirstBarStrategy(BaseStrategy):
    def __init__(self, symbol: str) -> None:
        super().__init__()
        self.symbol = symbol
        self.submitted_at: datetime | None = None

    def on_init(self, context: StrategyContext) -> None:
        return

    def on_bar(self, context: StrategyContext, bar: Bar) -> list:
        if self.submitted_at is None:
            self.submitted_at = bar.timestamp
            return [context.buy(self.symbol, volume=10.0)]
        return []


def test_buy_hold_strategy() -> None:
    symbol = "TEST"
    bars = _make_bars(symbol, [100.0, 101.0, 102.0, 103.0])
    config = BacktestConfig(
        symbol=symbol,
        start=bars[0].timestamp,
        end=bars[-1].timestamp,
        initial_cash=100_000.0,
        commission_rate=0.0,
        slippage_rate=0.0,
    )

    engine = EventDrivenBacktestEngine()
    result = engine.run(BuyHoldStrategy(symbol), bars, config)

    assert len(result.trades) == 1
    assert result.trades[0].volume == 100.0
    assert result.final_account.positions
    assert result.final_account.positions[0].volume == 100.0
    assert result.metrics.total_trades == 1


def test_commission_and_slippage_applied() -> None:
    symbol = "TEST"
    bars = _make_bars(symbol, [100.0, 100.0])
    config = BacktestConfig(
        symbol=symbol,
        start=bars[0].timestamp,
        end=bars[-1].timestamp,
        initial_cash=100_000.0,
        commission_rate=0.001,
        slippage_rate=0.01,
    )

    simulator = OrderSimulator(
        commission_rate=config.commission_rate,
        slippage_rate=config.slippage_rate,
    )
    order = Order(
        order_id="1",
        symbol=symbol,
        side=OrderSide.BUY,
        type=OrderType.MARKET,
        volume=10.0,
        timestamp=bars[1].timestamp,
        status=OrderStatus.SUBMITTED,
    )

    trade = simulator.execute_order(order, bar=bars[1])
    assert trade is not None
    assert trade.price == pytest.approx(100.0 * 1.01)
    assert trade.commission == pytest.approx(trade.price * trade.volume * 0.001)


def test_next_bar_execution_no_lookahead() -> None:
    symbol = "TEST"
    bars = _make_bars(symbol, [100.0, 200.0, 300.0])
    config = BacktestConfig(
        symbol=symbol,
        start=bars[0].timestamp,
        end=bars[-1].timestamp,
        initial_cash=100_000.0,
        commission_rate=0.0,
        slippage_rate=0.0,
    )

    strategy = BuyOnFirstBarStrategy(symbol)
    engine = EventDrivenBacktestEngine()
    result = engine.run(strategy, bars, config)

    assert strategy.submitted_at == bars[0].timestamp
    assert len(result.trades) == 1
    assert result.trades[0].timestamp == bars[1].timestamp
    assert result.trades[0].price == pytest.approx(200.0)
