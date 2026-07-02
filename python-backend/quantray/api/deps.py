"""FastAPI dependency injection and shared application state."""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

from quantray.config import Settings, get_settings
from quantray.data.downloader import DataDownloader
from quantray.data.feed import MarketDataFeed
from quantray.data.storage import DataStorage
from quantray.models import BacktestConfig, BacktestResult, OrderRequest
from quantray.services.paper_broker import PaperBroker

logger = logging.getLogger(__name__)


class AppState:
    """Container for services wired into route handlers."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.downloader = DataDownloader(
            settings.data_dir,
            use_mock_on_failure=True,
        )
        self.storage = DataStorage(
            settings.data_dir,
            downloader=self.downloader,
            use_mock_on_failure=True,
        )
        self.feed = MarketDataFeed()
        self.broker = self._load_broker(settings)
        self.backtest_engine = self._load_backtest_engine()

    @staticmethod
    def _load_broker(settings: Settings) -> PaperBroker:
        try:
            from quantray.execution.engine import ExecutionEngine  # noqa: F401

            logger.info("ExecutionEngine import available; using PaperBroker fallback for now")
        except ImportError:
            logger.debug("ExecutionEngine not available; using PaperBroker fallback")
        return PaperBroker(
            initial_cash=settings.initial_cash,
            commission_rate=settings.commission_rate,
        )

    @staticmethod
    def _load_backtest_engine() -> Any | None:
        try:
            from quantray.backtest.engine import BacktestEngine

            return BacktestEngine()
        except ImportError:
            logger.debug("BacktestEngine not available; using stub backtest runner")
            return None

    async def run_backtest(self, config: BacktestConfig) -> BacktestResult:
        if self.backtest_engine is not None:
            return await self._run_backtest_engine(config)
        return self._run_stub_backtest(config)

    async def _run_backtest_engine(self, config: BacktestConfig) -> BacktestResult:
        engine = self.backtest_engine
        if hasattr(engine, "run_async"):
            return await engine.run_async(config)
        return engine.run(config)

    def _run_stub_backtest(self, config: BacktestConfig) -> BacktestResult:
        from datetime import datetime, timezone

        from quantray.models import AccountInfo, PerformanceMetrics

        bars = self.storage.get_history(config.symbol, config.interval, config.start, config.end)
        final_value = config.initial_cash
        if bars:
            ret = (bars[-1].close - bars[0].close) / bars[0].close
            final_value = config.initial_cash * (1.0 + ret)

        metrics = PerformanceMetrics(
            total_return=(final_value - config.initial_cash) / config.initial_cash,
            annual_return=0.0,
            sharpe_ratio=0.0,
            max_drawdown=0.0,
            win_rate=0.0,
            total_trades=0,
        )
        return BacktestResult(
            config=config,
            metrics=metrics,
            equity_curve=[
                {"timestamp": config.start.isoformat(), "equity": config.initial_cash},
                {"timestamp": config.end.isoformat(), "equity": final_value},
            ],
            trades=[],
            final_account=AccountInfo(
                cash_balance=final_value,
                total_asset=final_value,
                positions=[],
                timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
            ),
        )

    def submit_order(self, request: OrderRequest):
        try:
            from quantray.execution.engine import ExecutionEngine

            if isinstance(self.broker, ExecutionEngine):
                return self.broker.submit_order(request)
        except ImportError:
            pass
        return self.broker.submit_order(request)

    def cancel_order(self, order_id: str):
        return self.broker.cancel_order(order_id)


@lru_cache
def get_app_state() -> AppState:
    return AppState(get_settings())


def get_settings_dep() -> Settings:
    return get_settings()


def get_state() -> AppState:
    return get_app_state()
