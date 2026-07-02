"""Shared data models for QuanTray platform."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    MARKET = "market"
    LIMIT = "limit"


class OrderStatus(str, Enum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    PARTIAL = "partial"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class Bar(BaseModel):
    timestamp: datetime
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: float


class Tick(BaseModel):
    timestamp: datetime
    symbol: str
    last_price: float
    bid_price: float
    ask_price: float
    last_volume: float
    bid_size: float = 0.0
    ask_size: float = 0.0


class OrderBookLevel(BaseModel):
    price: float
    size: float


class OrderBook(BaseModel):
    timestamp: datetime
    symbol: str
    bids: list[list[float]]
    asks: list[list[float]]


class OrderRequest(BaseModel):
    symbol: str
    side: OrderSide
    type: OrderType = OrderType.MARKET
    volume: float
    price: Optional[float] = None
    client_order_id: Optional[str] = None


class Order(BaseModel):
    order_id: str
    symbol: str
    side: OrderSide
    type: OrderType
    price: Optional[float] = None
    volume: float
    filled_volume: float = 0.0
    status: OrderStatus = OrderStatus.PENDING
    timestamp: datetime
    exchange_id: Optional[str] = None
    client_order_id: Optional[str] = None


class Trade(BaseModel):
    trade_id: str
    order_id: str
    symbol: str
    side: OrderSide
    price: float
    volume: float
    commission: float = 0.0
    timestamp: datetime


class Position(BaseModel):
    symbol: str
    volume: float
    avg_price: float
    pnl: float = 0.0
    realized_pnl: float = 0.0
    updated_at: datetime


class AccountInfo(BaseModel):
    cash_balance: float
    total_asset: float
    positions: list[Position] = Field(default_factory=list)
    timestamp: datetime


class BacktestConfig(BaseModel):
    symbol: str
    start: datetime
    end: datetime
    initial_cash: float = 100_000.0
    commission_rate: float = 0.0002
    slippage_rate: float = 0.001
    interval: str = "1d"
    mode: str = "bar"  # bar | tick | vectorized


class PerformanceMetrics(BaseModel):
    total_return: float
    annual_return: float
    sharpe_ratio: float
    max_drawdown: float
    win_rate: float
    total_trades: int
    profit_factor: float = 0.0


class BacktestResult(BaseModel):
    config: BacktestConfig
    metrics: PerformanceMetrics
    equity_curve: list[dict[str, Any]]
    trades: list[Trade]
    final_account: AccountInfo


class RiskConfig(BaseModel):
    max_position_pct: float = 0.3
    max_daily_loss_pct: float = 0.05
    max_drawdown_pct: float = 0.15
    max_order_size: float = 10_000.0
    max_single_symbol_pct: float = 0.2


class RiskAction(BaseModel):
    action: str  # block | alert | force_close
    reason: str
    symbol: Optional[str] = None
    severity: str = "warning"


class AlertEvent(BaseModel):
    id: str
    timestamp: datetime
    level: str  # info | warning | critical
    category: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class StrategyMeta(BaseModel):
    name: str
    version: str
    description: str
    params: dict[str, Any] = Field(default_factory=dict)


class AuditLogEntry(BaseModel):
    timestamp: datetime
    source: str
    action: str
    details: dict[str, Any] = Field(default_factory=dict)
