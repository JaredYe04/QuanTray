"""FastAPI dependency injection and shared application state."""

from __future__ import annotations

import logging
from functools import lru_cache

from quantray.api.state_extensions import init_data_layer
from quantray.backtest.service import BacktestService
from quantray.config import Settings, get_settings
from quantray.data.downloader import DataDownloader
from quantray.data.feed import MarketDataFeed
from quantray.data.storage import DataStorage
from quantray.execution.broker.mock import MockBrokerAdapter
from quantray.execution.engine import ExecutionEngine
from quantray.models import BacktestConfig, BacktestResult, OrderRequest, RiskConfig
from quantray.monitoring.alerts import AlertManager, AuditLogger
from quantray.risk.manager import RiskManager
from quantray.services.live_trading import LiveStrategyRunner
from quantray.services.simulated_account import SimulatedAccountManager
from quantray.strategy.loader import StrategyLoader

logger = logging.getLogger(__name__)


class AppState:
    """Container for services wired into route handlers."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.downloader = DataDownloader(
            settings.data_dir,
            use_mock_on_failure=True,
        )

        data_layer = init_data_layer(settings)
        self.data_sync = data_layer.data_sync
        self.session_factory = data_layer.session_factory

        self.storage = DataStorage(
            settings.data_dir,
            downloader=self.downloader,
            sync_service=self.data_sync,
            use_mock_on_failure=True,
        )
        self.feed = MarketDataFeed()
        self.strategy_loader = StrategyLoader()
        self.alerts = AlertManager()
        self.audit = AuditLogger()
        self.risk_manager = RiskManager(RiskConfig())
        self.broker = ExecutionEngine(
            broker=MockBrokerAdapter(
                initial_cash=settings.initial_cash,
                commission_rate=settings.commission_rate,
            ),
            risk_manager=self.risk_manager,
            audit_logger=self.audit,
        )
        self.backtest_service = BacktestService(self.storage, self.strategy_loader)
        self.account_manager = SimulatedAccountManager(self)
        self.live_runner = LiveStrategyRunner(self)
        self.account_manager.ensure_default_account()

    async def run_backtest(self, config: BacktestConfig) -> BacktestResult:
        return self.backtest_service.run(config)

    def submit_order(self, request: OrderRequest):
        mark_price = self._resolve_mark_price(request.symbol)
        if mark_price is not None and hasattr(self.broker.broker, "set_price"):
            self.broker.broker.set_price(request.symbol, mark_price)
        order = self.broker.submit_order(request, mark_price=mark_price)
        account = self.broker.get_account()
        self.record_account_snapshot(account)
        self.account_manager.persist_active()
        return order

    def _resolve_mark_price(self, symbol: str) -> float | None:
        from datetime import datetime, timezone

        start = datetime(2000, 1, 1, tzinfo=timezone.utc).replace(tzinfo=None)
        end = datetime.now(timezone.utc).replace(tzinfo=None)
        bars = self.storage.get_history(symbol, "1d", start, end)
        if bars:
            return bars[-1].close
        return None

    def cancel_order(self, order_id: str):
        return self.broker.cancel_order(order_id)

    def record_account_snapshot(self, account) -> None:
        from datetime import datetime, timezone

        from quantray.db.repository import AccountSnapshotRepository

        factory = getattr(self, "session_factory", None)
        if factory is None:
            return
        unrealized = sum(p.pnl for p in account.positions)
        with factory() as session:
            AccountSnapshotRepository(session).insert(
                timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
                total_asset=account.total_asset,
                cash_balance=account.cash_balance,
                unrealized_pnl=unrealized,
                account_id=self.account_manager.active_account_id,
            )


@lru_cache
def get_app_state() -> AppState:
    return AppState(get_settings())


def get_settings_dep() -> Settings:
    return get_settings()


def get_state() -> AppState:
    return get_app_state()
