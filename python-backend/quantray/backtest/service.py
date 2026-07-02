"""High-level backtest service wired to strategy loader and data storage."""

from __future__ import annotations

from quantray.backtest.engine import EventDrivenBacktestEngine
from quantray.data.storage import DataStorage
from quantray.models import BacktestConfig, BacktestResult
from quantray.strategy.loader import StrategyLoader


class BacktestService:
    """Runs event-driven backtests using loaded strategy plugins."""

    def __init__(self, storage: DataStorage, strategy_loader: StrategyLoader | None = None) -> None:
        self.storage = storage
        self.strategy_loader = strategy_loader or StrategyLoader()
        self.engine = EventDrivenBacktestEngine()

    def run(self, config: BacktestConfig) -> BacktestResult:
        from datetime import timedelta

        from quantray.utils.datetime_utils import normalize_dt

        start = normalize_dt(config.start)
        end = normalize_dt(config.end)
        assert start is not None and end is not None
        config = config.model_copy(update={"start": start, "end": end})

        warmup_days = 120
        load_start = config.start - timedelta(days=warmup_days)

        bars = self.storage.get_history(
            config.symbol,
            config.interval,
            load_start,
            config.end,
        )
        if not bars and self.storage.sync_service is not None:
            self.storage.sync_service.sync_bars(
                config.symbol,
                config.interval,
                load_start,
                config.end,
                full=True,
            )
            bars = self.storage.get_history(
                config.symbol,
                config.interval,
                load_start,
                config.end,
            )
        if not bars:
            raise ValueError(
                f"No historical data for {config.symbol} ({config.interval}) "
                f"between {load_start} and {config.end}"
            )

        params = dict(config.strategy_params)
        strategy = self.strategy_loader.load(config.strategy_name, params=params)
        return self.engine.run(strategy, bars, config)
