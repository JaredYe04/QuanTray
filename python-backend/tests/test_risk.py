"""Risk manager limit tests."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from quantray.models import AccountInfo, OrderRequest, OrderSide, Position, RiskConfig
from quantray.risk.manager import RiskManager


def _account(
    total_asset: float,
    cash: float | None = None,
    positions: list[Position] | None = None,
) -> AccountInfo:
    return AccountInfo(
        cash_balance=cash if cash is not None else total_asset,
        total_asset=total_asset,
        positions=positions or [],
        timestamp=datetime.now(timezone.utc),
    )


@pytest.fixture
def strict_risk() -> RiskManager:
    return RiskManager(
        RiskConfig(
            max_position_pct=0.2,
            max_daily_loss_pct=0.05,
            max_drawdown_pct=0.10,
            max_order_size=1_000.0,
            max_single_symbol_pct=0.15,
        )
    )


def test_max_order_size_block(strict_risk: RiskManager) -> None:
    order = OrderRequest(symbol="AAPL", side=OrderSide.BUY, volume=100, price=20.0)
    account = _account(total_asset=100_000.0)
    actions = strict_risk.check_order(order, account)
    blocks = [a for a in actions if a.action == "block"]
    assert len(blocks) == 1
    assert "max" in blocks[0].reason.lower()


def test_max_position_pct_block(strict_risk: RiskManager) -> None:
    order = OrderRequest(symbol="AAPL", side=OrderSide.BUY, volume=250, price=100.0)
    account = _account(total_asset=100_000.0)
    actions = strict_risk.check_order(order, account, mark_price=100.0)
    blocks = [a for a in actions if a.action == "block"]
    assert any("position" in a.reason.lower() for a in blocks)


def test_daily_loss_force_close(strict_risk: RiskManager) -> None:
    strict_risk.reset_session(100_000.0)
    account = _account(total_asset=94_000.0)
    actions = strict_risk.check_portfolio(account, [])
    force_close = [a for a in actions if a.action == "force_close"]
    assert len(force_close) >= 1
    assert "daily loss" in force_close[0].reason.lower()


def test_drawdown_force_close(strict_risk: RiskManager) -> None:
    strict_risk.reset_session(100_000.0)
    strict_risk._peak_equity = 100_000.0
    account = _account(total_asset=88_000.0)
    actions = strict_risk.check_portfolio(account, [])
    force_close = [a for a in actions if a.action == "force_close"]
    assert any("drawdown" in a.reason.lower() for a in force_close)


def test_order_within_limits_passes(strict_risk: RiskManager) -> None:
    order = OrderRequest(symbol="AAPL", side=OrderSide.BUY, volume=5, price=100.0)
    account = _account(total_asset=100_000.0)
    actions = strict_risk.check_order(order, account)
    blocks = [a for a in actions if a.action == "block"]
    assert len(blocks) == 0


def test_equity_history_drawdown_alert(strict_risk: RiskManager) -> None:
    history = [
        {"equity": 100_000.0},
        {"equity": 95_000.0},
        {"equity": 88_000.0},
    ]
    account = _account(total_asset=88_000.0)
    actions = strict_risk.check_portfolio(account, history)
    assert any(a.action == "alert" for a in actions)
