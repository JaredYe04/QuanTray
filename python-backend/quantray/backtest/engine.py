"""Event-driven backtest engine with strict time progression."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Callable, Iterable, Sequence
from uuid import uuid4

from quantray.backtest.metrics import calculate_metrics
from quantray.backtest.simulator import OrderSimulator
from quantray.models import (
    BacktestConfig,
    BacktestResult,
    Bar,
    Order,
    OrderRequest,
    OrderStatus,
    Tick,
    Trade,
)
from quantray.portfolio.manager import PortfolioManager
from quantray.strategy.base import BaseStrategy, StrategyContext


class EventDrivenBacktestEngine:
    """Bar/tick event-driven engine with next-bar order execution."""

    def __init__(self) -> None:
        self.current_time: datetime | None = None
        self._pending_orders: list[Order] = []
        self._portfolio: PortfolioManager | None = None
        self._simulator: OrderSimulator | None = None
        self._trades: list[Trade] = []
        self._strategy: BaseStrategy | None = None
        self._config: BacktestConfig | None = None
        self._last_prices: dict[str, float] = {}
        self._bar_history: dict[str, list[Bar]] = {}
        self._context: StrategyContext | None = None

    def submit_order(self, order: Order) -> None:
        self._pending_orders.append(order)

    def run(
        self,
        strategy: BaseStrategy,
        bars: Sequence[Bar | Tick],
        config: BacktestConfig,
    ) -> BacktestResult:
        filtered = self._filter_events(bars, config)
        if config.mode == "tick":
            return self._run_tick(strategy, filtered, config)  # type: ignore[arg-type]
        return self._run_bar(strategy, filtered, config)  # type: ignore[arg-type]

    def walk_forward(
        self,
        strategy_factory: Callable[[], BaseStrategy],
        bars: Sequence[Bar],
        config: BacktestConfig,
        train_bars: int,
        test_bars: int,
        step_bars: int | None = None,
    ) -> list[BacktestResult]:
        """Run rolling walk-forward windows over bar data."""
        if step_bars is None:
            step_bars = test_bars

        ordered = sorted(bars, key=lambda item: item.timestamp)
        results: list[BacktestResult] = []
        start = 0

        while start + train_bars + test_bars <= len(ordered):
            window = ordered[start : start + train_bars + test_bars]
            test_window = window[train_bars:]
            window_config = config.model_copy(
                update={
                    "start": test_window[0].timestamp,
                    "end": test_window[-1].timestamp,
                }
            )
            strategy = strategy_factory()
            results.append(self.run(strategy, test_window, window_config))
            start += step_bars

        return results

    @staticmethod
    def run_parallel(
        jobs: Iterable[tuple[Callable[[], BaseStrategy], Sequence[Bar | Tick], BacktestConfig]],
        max_workers: int | None = None,
    ) -> list[BacktestResult]:
        """Execute multiple backtests concurrently."""
        job_list = list(jobs)
        if not job_list:
            return []

        def _execute(
            payload: tuple[Callable[[], BaseStrategy], Sequence[Bar | Tick], BacktestConfig],
        ) -> BacktestResult:
            factory, bars, config = payload
            engine = EventDrivenBacktestEngine()
            return engine.run(factory(), bars, config)

        results: list[BacktestResult | None] = [None] * len(job_list)
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_map = {
                executor.submit(_execute, job): index for index, job in enumerate(job_list)
            }
            for future in as_completed(future_map):
                results[future_map[future]] = future.result()

        return [result for result in results if result is not None]

    def _run_bar(self, strategy: BaseStrategy, bars: list[Bar], config: BacktestConfig) -> BacktestResult:
        self._reset(strategy, config)
        context = self._build_context()
        strategy.on_init(context)

        for bar in bars:
            self.current_time = bar.timestamp
            self._last_prices[bar.symbol] = bar.close
            self._bar_history.setdefault(bar.symbol, []).append(bar)

            self._execute_pending(bar=bar)
            context = self._build_context()
            strategy.bind_context(context)
            requests = strategy.on_bar(context, bar)
            self._queue_order_requests(requests + strategy.drain_order_requests())
            self._record_equity(bar.timestamp, bar.symbol)

        context = self._build_context()
        strategy.on_stop(context)
        return self._build_result(config)

    def _run_tick(
        self, strategy: BaseStrategy, ticks: list[Tick], config: BacktestConfig
    ) -> BacktestResult:
        self._reset(strategy, config)
        context = self._build_context()
        strategy.on_init(context)

        for tick in ticks:
            self.current_time = tick.timestamp
            self._last_prices[tick.symbol] = tick.last_price

            self._execute_pending(tick=tick)
            context = self._build_context()
            strategy.bind_context(context)
            requests = strategy.on_tick(context, tick)
            self._queue_order_requests(requests + strategy.drain_order_requests())
            self._record_equity(tick.timestamp, tick.symbol)

        context = self._build_context()
        strategy.on_stop(context)
        return self._build_result(config)

    def _reset(self, strategy: BaseStrategy, config: BacktestConfig) -> None:
        self._config = config
        self._strategy = strategy
        self._pending_orders = []
        self._trades = []
        self._last_prices = {}
        self._bar_history = {}
        self._portfolio = PortfolioManager(config.initial_cash)
        self._simulator = OrderSimulator(
            commission_rate=config.commission_rate,
            slippage_rate=config.slippage_rate,
        )
        self._context = self._build_context()
        strategy.bind_context(self._context)

    def _build_context(self) -> StrategyContext:
        assert self._portfolio is not None
        positions = {position.symbol: position for position in self._portfolio.get_positions()}
        context = StrategyContext(
            cash=self._portfolio.cash,
            positions=positions,
            data=dict(self._bar_history),
        )
        self._context = context
        return context

    def _queue_order_requests(self, requests: list[OrderRequest]) -> None:
        for request in requests:
            self.submit_order(self._order_from_request(request))

    def _order_from_request(self, request: OrderRequest) -> Order:
        return Order(
            order_id=str(uuid4()),
            symbol=request.symbol,
            side=request.side,
            type=request.type,
            price=request.price,
            volume=request.volume,
            status=OrderStatus.SUBMITTED,
            timestamp=self.current_time or datetime.utcnow(),
            client_order_id=request.client_order_id,
        )

    def _execute_pending(self, bar: Bar | None = None, tick: Tick | None = None) -> None:
        assert self._simulator is not None
        assert self._portfolio is not None
        assert self._strategy is not None

        still_pending: list[Order] = []
        context = self._build_context()
        for order in self._pending_orders:
            if order.status in (OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED):
                continue

            trade = self._simulator.execute_order(order, bar=bar, tick=tick)
            if trade is None:
                still_pending.append(order)
                continue

            self._portfolio.update_on_trade(trade, self._last_prices)
            self._trades.append(trade)
            self._strategy.bind_context(context)
            self._strategy.on_order_filled(context, trade)

            if order.status == OrderStatus.PARTIAL:
                still_pending.append(order)

        self._pending_orders = still_pending

    def _record_equity(self, timestamp: datetime, symbol: str) -> None:
        assert self._portfolio is not None
        self._portfolio.record_equity(timestamp, self._last_prices, symbol)

    def _build_result(self, config: BacktestConfig) -> BacktestResult:
        assert self._portfolio is not None
        timestamp = self.current_time or config.end
        final_account = self._portfolio.get_account_info(self._last_prices, timestamp)

        def _point_time(point: dict) -> datetime:
            value = point["timestamp"]
            if isinstance(value, datetime):
                return value
            return datetime.fromisoformat(str(value).replace("Z", ""))

        equity_curve = [
            point
            for point in self._portfolio.equity_curve
            if config.start <= _point_time(point) <= config.end
        ]
        if not equity_curve:
            equity_curve = self._portfolio.equity_curve

        metrics = calculate_metrics(equity_curve, self._trades)
        return BacktestResult(
            config=config,
            metrics=metrics,
            equity_curve=equity_curve,
            trades=self._trades,
            final_account=final_account,
        )

    @staticmethod
    def _filter_events(
        events: Sequence[Bar | Tick],
        config: BacktestConfig,
    ) -> list[Bar | Tick]:
        filtered = [
            event
            for event in events
            if event.timestamp <= config.end and event.symbol == config.symbol
        ]
        return sorted(filtered, key=lambda item: item.timestamp)
