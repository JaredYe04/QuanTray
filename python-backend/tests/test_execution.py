"""Execution engine and mock broker tests."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from quantray.execution.broker.mock import MockBrokerAdapter
from quantray.execution.engine import ExecutionEngine
from quantray.models import OrderRequest, OrderSide, OrderStatus, OrderType
from quantray.monitoring.alerts import AuditLogger
from quantray.risk.manager import RiskManager


@pytest.fixture
def mock_broker() -> MockBrokerAdapter:
    broker = MockBrokerAdapter(initial_cash=100_000.0)
    broker.set_price("AAPL", 150.0)
    return broker


@pytest.fixture
def engine(mock_broker: MockBrokerAdapter) -> ExecutionEngine:
    return ExecutionEngine(
        broker=mock_broker,
        audit_logger=AuditLogger(),
    )


def test_mock_broker_market_order_fill(mock_broker: MockBrokerAdapter) -> None:
    order = mock_broker.place_order(
        OrderRequest(symbol="AAPL", side=OrderSide.BUY, volume=10)
    )
    assert order.status == OrderStatus.FILLED
    assert order.filled_volume == 10
    assert len(mock_broker.get_trades()) == 1

    account = mock_broker.get_account()
    assert account.cash_balance < 100_000.0
    positions = mock_broker.get_positions()
    assert len(positions) == 1
    assert positions[0].symbol == "AAPL"
    assert positions[0].volume == 10


def test_execution_engine_submit_and_track(engine: ExecutionEngine, mock_broker: MockBrokerAdapter) -> None:
    request = OrderRequest(
        symbol="AAPL",
        side=OrderSide.BUY,
        volume=5,
        client_order_id="client-001",
    )
    order = engine.submit_order(request, mark_price=150.0)
    assert order.status == OrderStatus.FILLED

    tracked = engine.get_order(order.order_id)
    assert tracked is not None
    assert tracked.order_id == order.order_id


def test_execution_engine_idempotency(engine: ExecutionEngine) -> None:
    request = OrderRequest(
        symbol="AAPL",
        side=OrderSide.BUY,
        volume=3,
        client_order_id="idem-001",
    )
    first = engine.submit_order(request, mark_price=150.0)
    second = engine.submit_order(request, mark_price=150.0)
    assert first.order_id == second.order_id
    assert len(engine.get_all_orders()) == 1


def test_execution_engine_cancel_order(engine: ExecutionEngine, mock_broker: MockBrokerAdapter) -> None:
    mock_broker.set_price("MSFT", 300.0)
    request = OrderRequest(
        symbol="MSFT",
        side=OrderSide.BUY,
        type=OrderType.LIMIT,
        volume=2,
        price=250.0,
    )
    order = engine.submit_order(request, mark_price=300.0)
    assert order.status == OrderStatus.SUBMITTED

    cancelled = engine.cancel_order(order.order_id)
    assert cancelled.status == OrderStatus.CANCELLED


def test_execution_engine_audit_logging(engine: ExecutionEngine) -> None:
    assert engine.audit_logger is not None
    engine.submit_order(
        OrderRequest(symbol="AAPL", side=OrderSide.BUY, volume=1),
        mark_price=150.0,
    )
    entries = engine.audit_logger.get_entries(source="execution_engine")
    assert len(entries) >= 1
    assert entries[0].action == "submit_order"


def test_market_data_subscription() -> None:
    broker = MockBrokerAdapter()
    ticks: list[float] = []

    def on_tick(tick) -> None:
        ticks.append(tick.last_price)

    broker.subscribe_market_data(["AAPL"], on_tick)
    broker.set_price("AAPL", 155.0)
    assert ticks == [155.0]
