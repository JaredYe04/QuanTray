"""Repository helpers for SQLite persistence."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session, joinedload

from quantray.db.models import (
    AccountPositionRow,
    AccountSnapshotRow,
    AccountTradeRow,
    AppLogRow,
    BarRow,
    InstrumentRow,
    QuoteRow,
    SimulatedAccountRow,
    SyncCursorRow,
    WatchlistItemRow,
    WatchlistRow,
)
from quantray.models import Bar, Position, Trade


def _normalize_dt(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value.astimezone().replace(tzinfo=None)
    return value


def bar_row_to_model(row: BarRow) -> Bar:
    return Bar(
        timestamp=row.timestamp,
        symbol=row.symbol,
        open=row.open,
        high=row.high,
        low=row.low,
        close=row.close,
        volume=row.volume,
    )


class BarRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def upsert_bars(self, bars: Sequence[Bar], interval: str, source: str) -> int:
        if not bars:
            return 0
        count = 0
        for bar in bars:
            ts = _normalize_dt(bar.timestamp)
            stmt = insert(BarRow).values(
                symbol=bar.symbol.upper(),
                interval=interval,
                timestamp=ts,
                open=bar.open,
                high=bar.high,
                low=bar.low,
                close=bar.close,
                volume=bar.volume,
                source=source,
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=["symbol", "interval", "timestamp"],
                set_={
                    "open": stmt.excluded.open,
                    "high": stmt.excluded.high,
                    "low": stmt.excluded.low,
                    "close": stmt.excluded.close,
                    "volume": stmt.excluded.volume,
                    "source": stmt.excluded.source,
                },
            )
            self._session.execute(stmt)
            count += 1
        self._session.commit()
        return count

    def get_bars_by_range(
        self,
        symbol: str,
        interval: str,
        start: datetime,
        end: datetime,
    ) -> list[Bar]:
        symbol = symbol.upper()
        start_naive = _normalize_dt(start)
        end_naive = _normalize_dt(end)
        rows = self._session.scalars(
            select(BarRow)
            .where(
                BarRow.symbol == symbol,
                BarRow.interval == interval,
                BarRow.timestamp >= start_naive,
                BarRow.timestamp <= end_naive,
            )
            .order_by(BarRow.timestamp)
        ).all()
        return [bar_row_to_model(row) for row in rows]

    def get_latest_bar(self, symbol: str, interval: str = "1d") -> Bar | None:
        symbol = symbol.upper()
        row = self._session.scalars(
            select(BarRow)
            .where(BarRow.symbol == symbol, BarRow.interval == interval)
            .order_by(BarRow.timestamp.desc())
            .limit(1)
        ).first()
        return bar_row_to_model(row) if row else None

    def get_earliest_bar(self, symbol: str, interval: str = "1d") -> Bar | None:
        symbol = symbol.upper()
        row = self._session.scalars(
            select(BarRow)
            .where(BarRow.symbol == symbol, BarRow.interval == interval)
            .order_by(BarRow.timestamp.asc())
            .limit(1)
        ).first()
        return bar_row_to_model(row) if row else None

    def count_bars(self, symbol: str, interval: str) -> int:
        symbol = symbol.upper()
        return int(
            self._session.scalar(
                select(func.count())
                .select_from(BarRow)
                .where(BarRow.symbol == symbol, BarRow.interval == interval)
            )
            or 0
        )

    def get_bounds(
        self, symbol: str, interval: str
    ) -> tuple[datetime | None, datetime | None]:
        symbol = symbol.upper()
        earliest = self._session.scalar(
            select(func.min(BarRow.timestamp)).where(
                BarRow.symbol == symbol, BarRow.interval == interval
            )
        )
        latest = self._session.scalar(
            select(func.max(BarRow.timestamp)).where(
                BarRow.symbol == symbol, BarRow.interval == interval
            )
        )
        return earliest, latest


class InstrumentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, symbol: str) -> InstrumentRow | None:
        return self._session.get(InstrumentRow, symbol.upper())

    def list_instruments(
        self,
        *,
        search: str | None = None,
        asset_class: str | None = None,
        featured: bool = False,
        tag: str | None = None,
        limit: int = 50,
    ) -> list[InstrumentRow]:
        stmt = select(InstrumentRow).order_by(InstrumentRow.symbol)
        if search:
            pattern = f"%{search.upper()}%"
            stmt = stmt.where(
                InstrumentRow.symbol.ilike(pattern)
                | InstrumentRow.name_en.ilike(pattern)
                | InstrumentRow.name_zh.ilike(pattern)
                | InstrumentRow.name.ilike(pattern)
            )
        if asset_class:
            stmt = stmt.where(InstrumentRow.asset_class == asset_class)
        rows = list(self._session.scalars(stmt).all())
        if featured or tag:
            filtered: list[InstrumentRow] = []
            for row in rows:
                tags = json.loads(row.tags or "[]")
                if featured and "featured" not in tags:
                    continue
                if tag and tag not in tags:
                    continue
                filtered.append(row)
            rows = filtered
        return rows[:limit]

    def upsert(
        self,
        symbol: str,
        *,
        name: str = "",
        name_en: str = "",
        name_zh: str = "",
        short_name: str = "",
        asset_class: str = "stock",
        exchange: str = "",
        currency: str = "USD",
        tags: list[str] | None = None,
        source_meta: dict | None = None,
    ) -> InstrumentRow:
        symbol = symbol.upper()
        row = self._session.get(InstrumentRow, symbol)
        meta_json = json.dumps(source_meta or {})
        tags_json = json.dumps(tags if tags is not None else [])
        display_name = name_en or name
        if row is None:
            row = InstrumentRow(
                symbol=symbol,
                name=display_name,
                name_en=name_en or display_name,
                name_zh=name_zh,
                short_name=short_name,
                asset_class=asset_class,
                exchange=exchange,
                currency=currency,
                tags=tags_json,
                source_meta=meta_json,
            )
            self._session.add(row)
        else:
            if display_name:
                row.name = display_name
                row.name_en = name_en or row.name_en or display_name
            if name_zh:
                row.name_zh = name_zh
            if short_name:
                row.short_name = short_name
            if asset_class:
                row.asset_class = asset_class or row.asset_class
            if exchange:
                row.exchange = exchange or row.exchange
            if currency:
                row.currency = currency or row.currency
            if tags is not None:
                row.tags = tags_json
            if source_meta is not None:
                row.source_meta = meta_json
        self._session.commit()
        self._session.refresh(row)
        return row

    def update(
        self,
        symbol: str,
        *,
        name_en: str | None = None,
        name_zh: str | None = None,
        short_name: str | None = None,
        tags: list[str] | None = None,
    ) -> InstrumentRow | None:
        row = self.get(symbol)
        if row is None:
            return None
        if name_en is not None:
            row.name_en = name_en
            row.name = name_en
        if name_zh is not None:
            row.name_zh = name_zh
        if short_name is not None:
            row.short_name = short_name
        if tags is not None:
            row.tags = json.dumps(tags)
        self._session.commit()
        self._session.refresh(row)
        return row

    def delete(self, symbol: str) -> bool:
        row = self._session.get(InstrumentRow, symbol.upper())
        if row is None:
            return False
        self._session.delete(row)
        self._session.commit()
        return True


class QuoteRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def upsert_quote(
        self,
        symbol: str,
        *,
        last: float,
        bid: float,
        ask: float,
        volume: float,
        timestamp: datetime,
    ) -> QuoteRow:
        symbol = symbol.upper()
        row = QuoteRow(
            symbol=symbol,
            timestamp=_normalize_dt(timestamp),
            last=last,
            bid=bid,
            ask=ask,
            volume=volume,
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return row

    def get_latest(self, symbol: str) -> QuoteRow | None:
        symbol = symbol.upper()
        return self._session.scalars(
            select(QuoteRow)
            .where(QuoteRow.symbol == symbol)
            .order_by(QuoteRow.timestamp.desc())
            .limit(1)
        ).first()


class SyncCursorRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, symbol: str, interval: str) -> SyncCursorRow | None:
        return self._session.scalars(
            select(SyncCursorRow).where(
                SyncCursorRow.symbol == symbol.upper(),
                SyncCursorRow.interval == interval,
            )
        ).first()

    def upsert(
        self,
        symbol: str,
        interval: str,
        *,
        last_sync_at: datetime,
        source: str,
        status: str = "ok",
        earliest_ts: datetime | None = None,
        latest_ts: datetime | None = None,
        bar_count: int | None = None,
    ) -> SyncCursorRow:
        symbol = symbol.upper()
        values = {
            "symbol": symbol,
            "interval": interval,
            "last_sync_at": _normalize_dt(last_sync_at),
            "source": source,
            "status": status,
        }
        if earliest_ts is not None:
            values["earliest_ts"] = _normalize_dt(earliest_ts)
        if latest_ts is not None:
            values["latest_ts"] = _normalize_dt(latest_ts)
        if bar_count is not None:
            values["bar_count"] = bar_count

        stmt = insert(SyncCursorRow).values(**values)
        update_set = {
            "last_sync_at": stmt.excluded.last_sync_at,
            "source": stmt.excluded.source,
            "status": stmt.excluded.status,
        }
        if earliest_ts is not None:
            update_set["earliest_ts"] = stmt.excluded.earliest_ts
        if latest_ts is not None:
            update_set["latest_ts"] = stmt.excluded.latest_ts
        if bar_count is not None:
            update_set["bar_count"] = stmt.excluded.bar_count

        stmt = stmt.on_conflict_do_update(
            index_elements=["symbol", "interval"],
            set_=update_set,
        )
        self._session.execute(stmt)
        self._session.commit()
        row = self.get(symbol, interval)
        assert row is not None
        return row


class AccountSnapshotRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def insert(
        self,
        *,
        timestamp: datetime,
        total_asset: float,
        cash_balance: float,
        unrealized_pnl: float = 0.0,
        account_id: int = 1,
    ) -> AccountSnapshotRow:
        row = AccountSnapshotRow(
            account_id=account_id,
            timestamp=_normalize_dt(timestamp),
            total_asset=total_asset,
            cash_balance=cash_balance,
            unrealized_pnl=unrealized_pnl,
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return row

    def list_range(
        self, start: datetime, end: datetime, account_id: int = 1
    ) -> list[AccountSnapshotRow]:
        start_naive = _normalize_dt(start)
        end_naive = _normalize_dt(end)
        return list(
            self._session.scalars(
                select(AccountSnapshotRow)
                .where(
                    AccountSnapshotRow.account_id == account_id,
                    AccountSnapshotRow.timestamp >= start_naive,
                    AccountSnapshotRow.timestamp <= end_naive,
                )
                .order_by(AccountSnapshotRow.timestamp)
            ).all()
        )

    def latest_before(self, before: datetime, account_id: int = 1) -> AccountSnapshotRow | None:
        before_naive = _normalize_dt(before)
        return self._session.scalars(
            select(AccountSnapshotRow)
            .where(
                AccountSnapshotRow.account_id == account_id,
                AccountSnapshotRow.timestamp <= before_naive,
            )
            .order_by(AccountSnapshotRow.timestamp.desc())
            .limit(1)
        ).first()

    def first_on_or_after(self, day_start: datetime, account_id: int = 1) -> AccountSnapshotRow | None:
        day_start_naive = _normalize_dt(day_start)
        return self._session.scalars(
            select(AccountSnapshotRow)
            .where(
                AccountSnapshotRow.account_id == account_id,
                AccountSnapshotRow.timestamp >= day_start_naive,
            )
            .order_by(AccountSnapshotRow.timestamp.asc())
            .limit(1)
        ).first()


class WatchlistRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(self) -> list[WatchlistRow]:
        return list(
            self._session.scalars(
                select(WatchlistRow)
                .options(joinedload(WatchlistRow.items))
                .order_by(WatchlistRow.id)
            ).unique().all()
        )

    def create(self, name: str) -> WatchlistRow:
        row = WatchlistRow(name=name)
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return row

    def get(self, watchlist_id: int) -> WatchlistRow | None:
        return self._session.scalars(
            select(WatchlistRow)
            .options(joinedload(WatchlistRow.items))
            .where(WatchlistRow.id == watchlist_id)
        ).unique().first()

    def rename(self, watchlist_id: int, name: str) -> WatchlistRow | None:
        wl = self.get(watchlist_id)
        if wl is None:
            return None
        wl.name = name
        self._session.commit()
        self._session.refresh(wl)
        return wl

    def delete(self, watchlist_id: int) -> bool:
        wl = self.get(watchlist_id)
        if wl is None:
            return False
        self._session.delete(wl)
        self._session.commit()
        return True

    def add_symbol(self, watchlist_id: int, symbol: str) -> WatchlistRow | None:
        wl = self.get(watchlist_id)
        if wl is None:
            return None
        symbol = symbol.upper()
        if not any(item.symbol == symbol for item in wl.items):
            max_order = max((item.sort_order for item in wl.items), default=-1)
            wl.items.append(
                WatchlistItemRow(
                    watchlist_id=watchlist_id,
                    symbol=symbol,
                    sort_order=max_order + 1,
                )
            )
            self._session.commit()
            self._session.refresh(wl)
        return wl

    def reorder_symbols(self, watchlist_id: int, symbols: list[str]) -> WatchlistRow | None:
        wl = self.get(watchlist_id)
        if wl is None:
            return None
        symbol_set = {s.upper() for s in symbols}
        if symbol_set != {item.symbol for item in wl.items}:
            return None
        order_map = {s.upper(): idx for idx, s in enumerate(symbols)}
        for item in wl.items:
            item.sort_order = order_map.get(item.symbol, item.sort_order)
        self._session.commit()
        self._session.refresh(wl)
        return wl

    def apply_symbol_action(
        self, watchlist_id: int, symbol: str, action: str
    ) -> WatchlistRow | None:
        wl = self.get(watchlist_id)
        if wl is None:
            return None
        symbol = symbol.upper()
        items = sorted(wl.items, key=lambda i: (-int(i.pinned or 0), i.sort_order, i.symbol))
        idx = next((i for i, it in enumerate(items) if it.symbol == symbol), None)
        if idx is None:
            return None
        item = items[idx]
        if action == "pin":
            item.pinned = 1
            item.sort_order = min(i.sort_order for i in items) - 1
        elif action == "unpin":
            item.pinned = 0
        elif action == "top" and idx > 0:
            items.pop(idx)
            items.insert(0, item)
            for i, it in enumerate(items):
                it.sort_order = i
                if i == 0:
                    it.pinned = 1
        elif action == "up" and idx > 0:
            items[idx - 1], items[idx] = items[idx], items[idx - 1]
            for i, it in enumerate(items):
                it.sort_order = i
        elif action == "down" and idx < len(items) - 1:
            items[idx + 1], items[idx] = items[idx], items[idx + 1]
            for i, it in enumerate(items):
                it.sort_order = i
        self._session.commit()
        self._session.refresh(wl)
        return wl

    def remove_symbol(self, watchlist_id: int, symbol: str) -> bool:
        symbol = symbol.upper()
        result = self._session.execute(
            delete(WatchlistItemRow).where(
                WatchlistItemRow.watchlist_id == watchlist_id,
                WatchlistItemRow.symbol == symbol,
            )
        )
        self._session.commit()
        return result.rowcount > 0


class SimulatedAccountRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(self) -> list[SimulatedAccountRow]:
        return list(
            self._session.scalars(
                select(SimulatedAccountRow)
                .options(
                    joinedload(SimulatedAccountRow.positions),
                    joinedload(SimulatedAccountRow.trades),
                )
                .order_by(SimulatedAccountRow.id)
            ).unique().all()
        )

    def get(self, account_id: int) -> SimulatedAccountRow | None:
        return self._session.scalars(
            select(SimulatedAccountRow)
            .options(
                joinedload(SimulatedAccountRow.positions),
                joinedload(SimulatedAccountRow.trades),
            )
            .where(SimulatedAccountRow.id == account_id)
        ).unique().first()

    def create(
        self,
        *,
        name: str,
        initial_cash: float,
        cash_balance: float,
        strategy_name: str = "",
        strategy_params: dict | None = None,
        seed_mode: str = "blank",
        seed_symbol: str = "",
        seed_start: datetime | None = None,
        now: datetime,
    ) -> SimulatedAccountRow:
        row = SimulatedAccountRow(
            name=name,
            initial_cash=initial_cash,
            cash_balance=cash_balance,
            strategy_name=strategy_name,
            strategy_params=json.dumps(strategy_params or {}),
            seed_mode=seed_mode,
            seed_symbol=seed_symbol,
            seed_start=seed_start,
            created_at=now,
            updated_at=now,
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return row

    def update_meta(
        self,
        account_id: int,
        *,
        name: str | None = None,
        strategy_name: str | None = None,
        strategy_params: dict | None = None,
    ) -> SimulatedAccountRow | None:
        row = self.get(account_id)
        if row is None:
            return None
        if name is not None:
            row.name = name
        if strategy_name is not None:
            row.strategy_name = strategy_name
        if strategy_params is not None:
            row.strategy_params = json.dumps(strategy_params)
        row.updated_at = datetime.now()
        self._session.commit()
        self._session.refresh(row)
        return row

    def delete(self, account_id: int) -> bool:
        row = self.get(account_id)
        if row is None:
            return False
        self._session.delete(row)
        self._session.commit()
        return True

    def save_broker_state(
        self,
        account_id: int,
        *,
        cash_balance: float,
        positions: list[Position],
        trades: list[Trade],
        now: datetime,
    ) -> SimulatedAccountRow | None:
        row = self.get(account_id)
        if row is None:
            return None
        row.cash_balance = cash_balance
        row.updated_at = now
        row.positions.clear()
        for pos in positions:
            row.positions.append(
                AccountPositionRow(
                    account_id=account_id,
                    symbol=pos.symbol,
                    volume=pos.volume,
                    avg_price=pos.avg_price,
                    realized_pnl=pos.realized_pnl,
                    updated_at=pos.updated_at,
                )
            )
        existing_trade_ids = {t.trade_id for t in row.trades}
        for trade in trades:
            if trade.trade_id in existing_trade_ids:
                continue
            row.trades.append(
                AccountTradeRow(
                    account_id=account_id,
                    trade_id=trade.trade_id,
                    order_id=trade.order_id,
                    symbol=trade.symbol,
                    side=trade.side.value if hasattr(trade.side, "value") else str(trade.side),
                    price=trade.price,
                    volume=trade.volume,
                    commission=trade.commission,
                    timestamp=trade.timestamp,
                )
            )
        self._session.commit()
        self._session.refresh(row)
        return row

    def positions_as_models(self, row: SimulatedAccountRow) -> list[Position]:
        return [
            Position(
                symbol=p.symbol,
                volume=p.volume,
                avg_price=p.avg_price,
                realized_pnl=p.realized_pnl,
                updated_at=p.updated_at,
            )
            for p in row.positions
        ]

    def trades_as_models(self, row: SimulatedAccountRow) -> list[Trade]:
        from quantray.models import OrderSide

        out: list[Trade] = []
        for t in row.trades:
            out.append(
                Trade(
                    trade_id=t.trade_id,
                    order_id=t.order_id,
                    symbol=t.symbol,
                    side=OrderSide(t.side),
                    price=t.price,
                    volume=t.volume,
                    commission=t.commission,
                    timestamp=t.timestamp,
                )
            )
        return out

    def list_trades(
        self,
        account_id: int,
        *,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 2000,
    ) -> list[Trade]:
        from quantray.models import OrderSide

        stmt = select(AccountTradeRow).where(AccountTradeRow.account_id == account_id)
        if start is not None:
            stmt = stmt.where(AccountTradeRow.timestamp >= _normalize_dt(start))
        if end is not None:
            stmt = stmt.where(AccountTradeRow.timestamp <= _normalize_dt(end))
        stmt = stmt.order_by(AccountTradeRow.timestamp.desc()).limit(limit)
        rows = self._session.scalars(stmt).all()
        return [
            Trade(
                trade_id=t.trade_id,
                order_id=t.order_id,
                symbol=t.symbol,
                side=OrderSide(t.side),
                price=t.price,
                volume=t.volume,
                commission=t.commission,
                timestamp=t.timestamp,
            )
            for t in rows
        ]


class AppLogRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def append(
        self,
        *,
        level: str,
        logger: str,
        message: str,
        timestamp: datetime,
    ) -> AppLogRow:
        row = AppLogRow(
            level=level.upper(),
            logger=logger,
            message=message,
            timestamp=_normalize_dt(timestamp),
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return row

    def list(
        self,
        *,
        level: str | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 500,
    ) -> list[AppLogRow]:
        stmt = select(AppLogRow)
        if level and level.upper() != "ALL":
            stmt = stmt.where(AppLogRow.level == level.upper())
        if start is not None:
            stmt = stmt.where(AppLogRow.timestamp >= _normalize_dt(start))
        if end is not None:
            stmt = stmt.where(AppLogRow.timestamp <= _normalize_dt(end))
        stmt = stmt.order_by(AppLogRow.timestamp.desc()).limit(limit)
        return list(self._session.scalars(stmt).all())

    def delete_older_than(self, *, days: int = 7) -> int:
        from datetime import timedelta

        cutoff = datetime.now() - timedelta(days=days)
        result = self._session.execute(
            delete(AppLogRow).where(AppLogRow.timestamp < cutoff)
        )
        self._session.commit()
        return result.rowcount or 0
