"""Live data refresh and strategy-driven paper trading for active accounts."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any

from quantray.db.repository import SimulatedAccountRepository, WatchlistRepository
from quantray.models import Bar, OrderRequest
from quantray.strategy.base import BaseStrategy, StrategyContext

if TYPE_CHECKING:
    from quantray.api.deps import AppState

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class LiveStrategyRunner:
    """Sync latest bars and run the active account's bound strategy on new data."""

    def __init__(self, state: AppState) -> None:
        self._state = state
        self._last_processed: dict[tuple[int, str], datetime] = {}
        self._strategies: dict[int, BaseStrategy] = {}
        self._initialized: set[int] = set()
        self._bar_history: dict[int, dict[str, list[Bar]]] = {}
        self._last_run: datetime | None = None
        self._last_result: dict[str, Any] = {}

    def reset_account(self, account_id: int) -> None:
        self._initialized.discard(account_id)
        self._strategies.pop(account_id, None)
        self._bar_history.pop(account_id, None)
        keys = [k for k in self._last_processed if k[0] == account_id]
        for key in keys:
            del self._last_processed[key]

    def refresh_and_trade(self) -> dict[str, Any]:
        """Pull latest market data and execute strategy on any new bars."""
        now = _utcnow()
        account_mgr = self._state.account_manager
        account_id = account_mgr.active_account_id

        with self._open_session() as session:
            row = SimulatedAccountRepository(session).get(account_id)
            if row is None:
                return {"ok": False, "message": "No active account"}

        symbols = self._collect_symbols(row)
        synced: list[dict[str, Any]] = []

        sync = getattr(self._state, "data_sync", None)
        start = now - timedelta(days=400)
        for symbol in symbols:
            bars_synced = 0
            if sync is not None:
                result = sync.sync_bars(symbol, "1d", start, now, full=False)
                bars_synced = result.bars_synced
            self._state.storage.clear_cache()
            bars = self._state.storage.get_history(symbol, "1d", start, now, refresh=True)
            self._bar_history.setdefault(account_id, {})[symbol] = bars
            synced.append({"symbol": symbol, "bars_synced": bars_synced, "total_bars": len(bars)})

        orders_submitted: list[dict[str, Any]] = []
        if row.strategy_name:
            new_bars = self._new_bars(account_id, symbols)
            if new_bars and account_id not in self._initialized:
                self._init_strategy(account_id, row)
            for bar in new_bars:
                submitted = self._process_bar(account_id, row, bar)
                orders_submitted.extend(submitted)

        if orders_submitted:
            account_mgr.persist_active()

        self._last_run = now
        self._last_result = {
            "ok": True,
            "account_id": account_id,
            "strategy": row.strategy_name or None,
            "symbols": symbols,
            "synced": synced,
            "orders": orders_submitted,
            "ran_at": now.isoformat(),
        }
        return self._last_result

    def status(self) -> dict[str, Any]:
        return {
            "last_run": self._last_run.isoformat() if self._last_run else None,
            "last_result": self._last_result,
        }

    def _open_session(self):
        factory = getattr(self._state, "session_factory", None)
        if factory is None:
            raise RuntimeError("Database not initialized")
        return factory()

    def _collect_symbols(self, row) -> list[str]:
        symbols: set[str] = set()
        if row.seed_symbol:
            for part in row.seed_symbol.split(","):
                sym = part.strip().upper()
                if sym:
                    symbols.add(sym)
        with self._open_session() as session:
            acct = SimulatedAccountRepository(session).get(row.id)
            if acct:
                for pos in acct.positions:
                    symbols.add(pos.symbol.upper())
            for wl in WatchlistRepository(session).list_all():
                for item in wl.items:
                    symbols.add(item.symbol.upper())
        if not symbols:
            symbols.add("SPY")
        return sorted(symbols)

    def _strategy_params(self, row) -> dict:
        try:
            return json.loads(row.strategy_params or "{}")
        except json.JSONDecodeError:
            return {}

    def _get_strategy(self, account_id: int, row) -> BaseStrategy:
        if account_id not in self._strategies:
            params = self._strategy_params(row)
            self._strategies[account_id] = self._state.strategy_loader.load(
                row.strategy_name, params=params
            )
        return self._strategies[account_id]

    def _build_context(self, account_id: int) -> StrategyContext:
        account = self._state.broker.get_account()
        positions = {p.symbol: p for p in account.positions}
        data = dict(self._bar_history.get(account_id, {}))
        return StrategyContext(cash=account.cash_balance, positions=positions, data=data)

    def _init_strategy(self, account_id: int, row) -> None:
        strategy = self._get_strategy(account_id, row)
        context = self._build_context(account_id)
        strategy.on_init(context)
        self._initialized.add(account_id)

    def _new_bars(self, account_id: int, symbols: list[str]) -> list[Bar]:
        history = self._bar_history.get(account_id, {})
        pending: list[Bar] = []
        for symbol in symbols:
            bars = history.get(symbol, [])
            if not bars:
                continue
            key = (account_id, symbol)
            last_ts = self._last_processed.get(key)
            if last_ts is None:
                self._last_processed[key] = bars[-1].timestamp
                continue
            for bar in bars:
                if bar.timestamp > last_ts:
                    pending.append(bar)
        return sorted(pending, key=lambda b: b.timestamp)

    def _process_bar(self, account_id: int, row, bar: Bar) -> list[dict[str, Any]]:
        strategy = self._get_strategy(account_id, row)
        context = self._build_context(account_id)
        strategy.bind_context(context)
        requests = list(strategy.on_bar(context, bar)) + strategy.drain_order_requests()

        submitted: list[dict[str, Any]] = []
        for req in requests:
            if hasattr(self._state.broker.broker, "set_price"):
                self._state.broker.broker.set_price(bar.symbol, bar.close)
            try:
                order = self._state.submit_order(req)
                submitted.append(
                    {
                        "order_id": order.order_id,
                        "symbol": order.symbol,
                        "side": order.side.value,
                        "volume": order.volume,
                        "status": order.status.value,
                    }
                )
            except Exception as exc:
                logger.warning("Strategy order rejected: %s", exc)

        self._last_processed[(account_id, bar.symbol)] = bar.timestamp
        return submitted
