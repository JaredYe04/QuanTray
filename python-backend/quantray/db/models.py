"""SQLAlchemy ORM models — see docs/INTEGRATION.md."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class InstrumentRow(Base):
    __tablename__ = "instruments"

    symbol: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(256), default="")
    name_en: Mapped[str] = mapped_column(String(256), default="")
    name_zh: Mapped[str] = mapped_column(String(256), default="")
    short_name: Mapped[str] = mapped_column(String(64), default="")
    asset_class: Mapped[str] = mapped_column(String(16), default="stock")
    exchange: Mapped[str] = mapped_column(String(32), default="")
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    tags: Mapped[str] = mapped_column(Text, default="[]")
    source_meta: Mapped[str] = mapped_column(Text, default="{}")


class BarRow(Base):
    __tablename__ = "bars"
    __table_args__ = (UniqueConstraint("symbol", "interval", "timestamp", name="uq_bar"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    interval: Mapped[str] = mapped_column(String(8), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, index=True)
    open: Mapped[float] = mapped_column(Float)
    high: Mapped[float] = mapped_column(Float)
    low: Mapped[float] = mapped_column(Float)
    close: Mapped[float] = mapped_column(Float)
    volume: Mapped[float] = mapped_column(Float, default=0.0)
    source: Mapped[str] = mapped_column(String(32), default="")


class QuoteRow(Base):
    __tablename__ = "quotes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime)
    last: Mapped[float] = mapped_column(Float)
    bid: Mapped[float] = mapped_column(Float, default=0.0)
    ask: Mapped[float] = mapped_column(Float, default=0.0)
    volume: Mapped[float] = mapped_column(Float, default=0.0)


class SyncCursorRow(Base):
    __tablename__ = "sync_cursors"
    __table_args__ = (UniqueConstraint("symbol", "interval", name="uq_sync"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32))
    interval: Mapped[str] = mapped_column(String(8))
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    earliest_ts: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    latest_ts: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    bar_count: Mapped[int] = mapped_column(Integer, default=0)
    source: Mapped[str] = mapped_column(String(32), default="")
    status: Mapped[str] = mapped_column(String(16), default="ok")


class AccountSnapshotRow(Base):
    __tablename__ = "account_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(Integer, index=True, default=1)
    timestamp: Mapped[datetime] = mapped_column(DateTime, index=True)
    total_asset: Mapped[float] = mapped_column(Float)
    cash_balance: Mapped[float] = mapped_column(Float)
    unrealized_pnl: Mapped[float] = mapped_column(Float, default=0.0)


class SimulatedAccountRow(Base):
    __tablename__ = "simulated_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128))
    initial_cash: Mapped[float] = mapped_column(Float)
    cash_balance: Mapped[float] = mapped_column(Float)
    strategy_name: Mapped[str] = mapped_column(String(64), default="")
    strategy_params: Mapped[str] = mapped_column(Text, default="{}")
    seed_mode: Mapped[str] = mapped_column(String(16), default="blank")
    seed_symbol: Mapped[str] = mapped_column(String(32), default="")
    seed_start: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime)

    positions: Mapped[list[AccountPositionRow]] = relationship(
        back_populates="account", cascade="all, delete-orphan"
    )
    trades: Mapped[list[AccountTradeRow]] = relationship(
        back_populates="account", cascade="all, delete-orphan"
    )


class AccountPositionRow(Base):
    __tablename__ = "account_positions"
    __table_args__ = (UniqueConstraint("account_id", "symbol", name="uq_acct_pos"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("simulated_accounts.id"), index=True)
    symbol: Mapped[str] = mapped_column(String(32))
    volume: Mapped[float] = mapped_column(Float)
    avg_price: Mapped[float] = mapped_column(Float)
    realized_pnl: Mapped[float] = mapped_column(Float, default=0.0)
    updated_at: Mapped[datetime] = mapped_column(DateTime)

    account: Mapped[SimulatedAccountRow] = relationship(back_populates="positions")


class AccountTradeRow(Base):
    __tablename__ = "account_trades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("simulated_accounts.id"), index=True)
    trade_id: Mapped[str] = mapped_column(String(64), unique=True)
    order_id: Mapped[str] = mapped_column(String(64))
    symbol: Mapped[str] = mapped_column(String(32))
    side: Mapped[str] = mapped_column(String(8))
    price: Mapped[float] = mapped_column(Float)
    volume: Mapped[float] = mapped_column(Float)
    commission: Mapped[float] = mapped_column(Float, default=0.0)
    timestamp: Mapped[datetime] = mapped_column(DateTime, index=True)

    account: Mapped[SimulatedAccountRow] = relationship(back_populates="trades")


class WatchlistRow(Base):
    __tablename__ = "watchlists"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128))

    items: Mapped[list[WatchlistItemRow]] = relationship(back_populates="watchlist", cascade="all, delete-orphan")


class WatchlistItemRow(Base):
    __tablename__ = "watchlist_items"
    __table_args__ = (UniqueConstraint("watchlist_id", "symbol", name="uq_wl_symbol"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    watchlist_id: Mapped[int] = mapped_column(ForeignKey("watchlists.id"))
    symbol: Mapped[str] = mapped_column(String(32))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    pinned: Mapped[int] = mapped_column(Integer, default=0)

    watchlist: Mapped[WatchlistRow] = relationship(back_populates="items")


class UserLayoutRow(Base):
    __tablename__ = "user_layouts"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="[]")


class AppLogRow(Base):
    __tablename__ = "app_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    level: Mapped[str] = mapped_column(String(16), index=True)
    logger: Mapped[str] = mapped_column(String(128), default="")
    message: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(DateTime, index=True)
