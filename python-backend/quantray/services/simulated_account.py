"""Simulated (paper) account persistence and switching."""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

from quantray.db.repository import AccountSnapshotRepository, SimulatedAccountRepository
from quantray.models import (
    AccountInfo,
    BacktestConfig,
    OrderSide,
    Position,
    SimulatedAccountCreate,
    SimulatedAccountSummary,
    Trade,
)

if TYPE_CHECKING:
    from quantray.api.deps import AppState


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _preset_start(preset: str) -> datetime:
    now = _utcnow()
    mapping = {
        "1w": timedelta(days=7),
        "1m": timedelta(days=30),
        "1q": timedelta(days=91),
        "6m": timedelta(days=182),
        "1y": timedelta(days=365),
    }
    return now - mapping.get(preset, mapping["1m"])


def _resolve_seed_symbols(payload: SimulatedAccountCreate) -> list[str]:
    raw = payload.seed_symbols or ([payload.seed_symbol] if payload.seed_symbol else ["SPY"])
    seen: set[str] = set()
    symbols: list[str] = []
    for sym in raw:
        upper = sym.strip().upper()
        if upper and upper not in seen:
            seen.add(upper)
            symbols.append(upper)
    return symbols or ["SPY"]


def _pnl_from_snapshot_days(
    snaps: list, current_total: float
) -> tuple[float | None, float | None, float | None, float | None]:
    if not snaps:
        return None, None, None, None

    by_date: dict = {}
    for snap in snaps:
        day = snap.timestamp.date()
        by_date.setdefault(day, []).append(snap)

    dates = sorted(by_date.keys())
    daily_pnl = daily_pnl_pct = prev_daily_pnl = prev_daily_pnl_pct = None

    if dates:
        last_day = sorted(by_date[dates[-1]], key=lambda s: s.timestamp)
        day_open = last_day[0].total_asset
        daily_pnl = current_total - day_open
        daily_pnl_pct = daily_pnl / day_open if day_open else 0.0

    if len(dates) >= 2:
        prev_day = sorted(by_date[dates[-2]], key=lambda s: s.timestamp)
        prev_open = prev_day[0].total_asset
        prev_close = prev_day[-1].total_asset
        prev_daily_pnl = prev_close - prev_open
        prev_daily_pnl_pct = prev_daily_pnl / prev_open if prev_open else 0.0

    return daily_pnl, daily_pnl_pct, prev_daily_pnl, prev_daily_pnl_pct


def _merge_equity_curves(curves: list[list[dict]]) -> list[dict]:
    totals: dict[str, float] = {}
    for curve in curves:
        for point in curve:
            ts = point.get("timestamp") or point.get("time")
            if isinstance(ts, datetime):
                key = ts.isoformat()
            elif isinstance(ts, str):
                key = ts
            else:
                continue
            totals[key] = totals.get(key, 0.0) + float(
                point.get("equity", point.get("total_asset", 0))
            )
    return [{"timestamp": k, "equity": v} for k, v in sorted(totals.items())]


class SimulatedAccountManager:
    def __init__(self, state: AppState) -> None:
        self._state = state
        self.active_account_id: int = 1

    def _factory(self):
        factory = getattr(self._state, "session_factory", None)
        if factory is None:
            raise RuntimeError("Database not initialized")
        return factory

    def _open_session(self):
        return self._factory()()

    def ensure_default_account(self) -> None:
        factory = getattr(self._state, "session_factory", None)
        if factory is None:
            return
        with factory() as session:
            repo = SimulatedAccountRepository(session)
            accounts = repo.list_all()
            if accounts:
                self.active_account_id = accounts[0].id
                self.load_account_into_broker(accounts[0].id)
                return
            now = _utcnow()
            row = repo.create(
                name="默认账户",
                initial_cash=self._state.settings.initial_cash,
                cash_balance=self._state.settings.initial_cash,
                now=now,
            )
            self.active_account_id = row.id

    def persist_active(self) -> None:
        broker = self._state.broker.broker
        account = broker.get_account()
        trades = broker.export_trades()
        now = _utcnow()
        with self._open_session() as session:
            SimulatedAccountRepository(session).save_broker_state(
                self.active_account_id,
                cash_balance=account.cash_balance,
                positions=account.positions,
                trades=trades,
                now=now,
            )

    def load_account_into_broker(self, account_id: int) -> None:
        with self._open_session() as session:
            repo = SimulatedAccountRepository(session)
            row = repo.get(account_id)
            if row is None:
                raise ValueError(f"Account {account_id} not found")
            positions = repo.positions_as_models(row)
            trades = repo.trades_as_models(row)
            prices = {}
            for pos in positions:
                mark = self._state._resolve_mark_price(pos.symbol)
                if mark is not None:
                    prices[pos.symbol] = mark
            broker = self._state.broker.broker
            broker.restore_state(
                cash=row.cash_balance,
                positions=positions,
                trades=trades,
                prices=prices,
                initial_cash=row.initial_cash,
            )
            self.active_account_id = account_id

    def switch_account(self, account_id: int) -> None:
        self.persist_active()
        self.load_account_into_broker(account_id)
        live = getattr(self._state, "live_runner", None)
        if live is not None:
            live.reset_account(account_id)

    def list_accounts(self) -> list[SimulatedAccountSummary]:
        broker = self._state.broker.broker
        live = broker.get_account()
        with self._open_session() as session:
            repo = SimulatedAccountRepository(session)
            rows = repo.list_all()
        summaries: list[SimulatedAccountSummary] = []
        for row in rows:
            if row.id == self.active_account_id:
                total = live.total_asset
                cash = live.cash_balance
            else:
                pos_value = sum(p.volume * p.avg_price for p in row.positions)
                total = row.cash_balance + pos_value
                cash = row.cash_balance
            summaries.append(
                SimulatedAccountSummary(
                    id=row.id,
                    name=row.name,
                    initial_cash=row.initial_cash,
                    cash_balance=cash,
                    total_asset=total,
                    strategy_name=row.strategy_name,
                    seed_mode=row.seed_mode,
                    seed_symbol=row.seed_symbol,
                    created_at=row.created_at,
                    updated_at=row.updated_at,
                    is_active=row.id == self.active_account_id,
                )
            )
        return summaries

    def create_account(self, payload: SimulatedAccountCreate) -> SimulatedAccountSummary:
        self.persist_active()
        now = _utcnow()
        row_id: int | None = None
        if payload.mode == "backtest":
            start = _preset_start(payload.seed_preset)
            symbols = _resolve_seed_symbols(payload)
            sync = getattr(self._state, "data_sync", None)
            cash_each = payload.initial_cash / len(symbols)
            results = []
            for symbol in symbols:
                if sync is not None:
                    sync.sync_bars(symbol, "1d", start, now, full=False)
                config = BacktestConfig(
                    symbol=symbol,
                    start=start,
                    end=now,
                    initial_cash=cash_each,
                    commission_rate=payload.commission_rate,
                    slippage_rate=payload.slippage_rate,
                    strategy_name=payload.strategy_name,
                    strategy_params=payload.strategy_params,
                )
                try:
                    results.append(self._state.backtest_service.run(config))
                except ValueError as exc:
                    raise RuntimeError(str(exc)) from exc

            final_cash = sum(r.final_account.cash_balance for r in results)
            merged_positions: list[Position] = []
            merged_trades: list[Trade] = []
            for result in results:
                merged_positions.extend(result.final_account.positions)
                merged_trades.extend(result.trades)
            merged_equity = _merge_equity_curves([r.equity_curve for r in results])
            seed_label = ",".join(symbols)

            with self._open_session() as session:
                repo = SimulatedAccountRepository(session)
                row = repo.create(
                    name=payload.name,
                    initial_cash=payload.initial_cash,
                    cash_balance=final_cash,
                    strategy_name=payload.strategy_name,
                    strategy_params=payload.strategy_params,
                    seed_mode="backtest",
                    seed_symbol=seed_label,
                    seed_start=start,
                    now=now,
                )
                row_id = row.id
                repo.save_broker_state(
                    row_id,
                    cash_balance=final_cash,
                    positions=merged_positions,
                    trades=merged_trades,
                    now=now,
                )
                snap_repo = AccountSnapshotRepository(session)
                for point in merged_equity:
                    ts = point.get("timestamp") or point.get("time")
                    if isinstance(ts, str):
                        ts_dt = datetime.fromisoformat(ts.replace("Z", "+00:00")).replace(tzinfo=None)
                    elif isinstance(ts, datetime):
                        ts_dt = ts.replace(tzinfo=None) if ts.tzinfo else ts
                    else:
                        continue
                    snap_repo.insert(
                        timestamp=ts_dt,
                        total_asset=float(point.get("equity", point.get("total_asset", 0))),
                        cash_balance=final_cash,
                        unrealized_pnl=0.0,
                        account_id=row_id,
                    )
        else:
            with self._open_session() as session:
                repo = SimulatedAccountRepository(session)
                row = repo.create(
                    name=payload.name,
                    initial_cash=payload.initial_cash,
                    cash_balance=payload.initial_cash,
                    now=now,
                )
                row_id = row.id
        if row_id is None:
            raise RuntimeError("Failed to create account")
        self.load_account_into_broker(row_id)
        accounts = self.list_accounts()
        return next(a for a in accounts if a.id == row_id)

    def update_account(
        self,
        account_id: int,
        *,
        name: str | None = None,
        strategy_name: str | None = None,
        strategy_params: dict | None = None,
    ) -> SimulatedAccountSummary | None:
        with self._open_session() as session:
            row = SimulatedAccountRepository(session).update_meta(
                account_id,
                name=name,
                strategy_name=strategy_name,
                strategy_params=strategy_params,
            )
            if row is None:
                return None
        live = getattr(self._state, "live_runner", None)
        if live is not None:
            live.reset_account(account_id)
        accounts = self.list_accounts()
        return next((a for a in accounts if a.id == account_id), None)

    def delete_account(self, account_id: int) -> bool:
        if account_id == self.active_account_id:
            accounts = self.list_accounts()
            if len(accounts) <= 1:
                return False
        with self._open_session() as session:
            ok = SimulatedAccountRepository(session).delete(account_id)
        if ok and account_id == self.active_account_id:
            remaining = self.list_accounts()
            if remaining:
                self.load_account_into_broker(remaining[0].id)
        return ok

    def export_csv(self, account_id: int) -> str:
        with self._open_session() as session:
            repo = SimulatedAccountRepository(session)
            row = repo.get(account_id)
            if row is None:
                return ""
            trades = repo.trades_as_models(row)
            snaps = AccountSnapshotRepository(session).list_range(
                datetime(2000, 1, 1), _utcnow(), account_id=account_id
            )
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["section", "field1", "field2", "field3", "field4", "field5", "field6"])
        writer.writerow(["account", row.name, row.initial_cash, row.cash_balance, row.seed_mode, row.strategy_name, ""])
        for s in snaps:
            writer.writerow(["snapshot", s.timestamp.isoformat(), s.total_asset, s.cash_balance, s.unrealized_pnl, "", ""])
        for t in trades:
            writer.writerow(["trade", t.timestamp.isoformat(), t.symbol, t.side.value, t.price, t.volume, t.commission])
        return buf.getvalue()

    def enrich_account(self, account: AccountInfo) -> AccountInfo:
        with self._open_session() as session:
            repo = SimulatedAccountRepository(session)
            row = repo.get(self.active_account_id)
            snap_repo = AccountSnapshotRepository(session)
            now = _utcnow()
            today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            yesterday_start = today_start - timedelta(days=1)

            snaps = snap_repo.list_range(datetime(2000, 1, 1), now, self.active_account_id)
            open_today = snap_repo.first_on_or_after(today_start, self.active_account_id)
            open_yesterday = snap_repo.first_on_or_after(yesterday_start, self.active_account_id)
            close_yesterday = snap_repo.latest_before(today_start, self.active_account_id)

            daily_pnl = None
            daily_pnl_pct = None
            prev_daily_pnl = None
            prev_daily_pnl_pct = None

            if row and row.seed_mode == "backtest" and snaps:
                daily_pnl, daily_pnl_pct, prev_daily_pnl, prev_daily_pnl_pct = _pnl_from_snapshot_days(
                    snaps, account.total_asset
                )
            elif open_today:
                base = open_today.total_asset
                daily_pnl = account.total_asset - base
                daily_pnl_pct = daily_pnl / base if base else 0.0
                if open_yesterday and close_yesterday:
                    prev_base = open_yesterday.total_asset
                    prev_close = close_yesterday.total_asset
                    prev_daily_pnl = prev_close - prev_base
                    prev_daily_pnl_pct = prev_daily_pnl / prev_base if prev_base else 0.0
            elif snaps:
                daily_pnl, daily_pnl_pct, prev_daily_pnl, prev_daily_pnl_pct = _pnl_from_snapshot_days(
                    snaps, account.total_asset
                )

            initial_cash = row.initial_cash if row else None
            total_return_pct = None
            annual_return_pct = None
            if initial_cash and initial_cash > 0:
                total_return_pct = (account.total_asset - initial_cash) / initial_cash
                if snaps and len(snaps) >= 2:
                    span_days = max((snaps[-1].timestamp - snaps[0].timestamp).days, 1)
                    years = span_days / 365.25
                    if years > 0 and total_return_pct > -1:
                        annual_return_pct = (1 + total_return_pct) ** (1 / years) - 1

        return account.model_copy(
            update={
                "account_id": self.active_account_id,
                "account_name": row.name if row else None,
                "daily_pnl": daily_pnl,
                "daily_pnl_pct": daily_pnl_pct,
                "prev_daily_pnl": prev_daily_pnl,
                "prev_daily_pnl_pct": prev_daily_pnl_pct,
                "initial_cash": initial_cash,
                "total_return_pct": total_return_pct,
                "annual_return_pct": annual_return_pct,
            }
        )
