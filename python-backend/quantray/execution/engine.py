"""Order execution engine with lifecycle tracking and idempotency."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Callable, Optional

from quantray.execution.broker.base import BaseBrokerAdapter
from quantray.models import Order, OrderRequest, OrderStatus, RiskAction, Trade
from quantray.monitoring.alerts import AuditLogger
from quantray.risk.manager import RiskManager


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ExecutionEngine:
    """Routes order requests to a broker and tracks order lifecycle."""

    def __init__(
        self,
        broker: BaseBrokerAdapter,
        risk_manager: Optional[RiskManager] = None,
        audit_logger: Optional[AuditLogger] = None,
        on_trade: Optional[Callable[[Trade], None]] = None,
    ) -> None:
        self.broker = broker
        self.risk_manager = risk_manager
        self.audit_logger = audit_logger
        self.on_trade = on_trade
        self._orders: dict[str, Order] = {}
        self._client_order_index: dict[str, str] = {}

    def submit_order(
        self,
        request: OrderRequest,
        mark_price: Optional[float] = None,
    ) -> Order:
        """Submit an order with idempotency on client_order_id."""
        if request.client_order_id:
            existing_id = self._client_order_index.get(request.client_order_id)
            if existing_id is not None:
                return self._orders[existing_id]

        if self.risk_manager is not None:
            account = self.broker.get_account()
            risk_actions = self.risk_manager.check_order(request, account, mark_price)
            blocked = [a for a in risk_actions if a.action == "block"]
            if blocked:
                order = self._create_rejected_order(request, blocked[0].reason)
                self._track_order(order)
                self._audit("submit_order", {"request": request.model_dump(), "blocked": True})
                return order

        broker_order = self.broker.place_order(request)
        self._track_order(broker_order)
        self._audit(
            "submit_order",
            {
                "request": request.model_dump(mode="json"),
                "order_id": broker_order.order_id,
                "status": broker_order.status.value,
            },
        )
        return broker_order

    def cancel_order(self, order_id: str) -> Order:
        """Cancel an order and sync local state."""
        order = self.broker.cancel_order(order_id)
        self._orders[order.order_id] = order
        self._audit("cancel_order", {"order_id": order_id, "status": order.status.value})
        return order

    def get_order(self, order_id: str) -> Optional[Order]:
        """Return cached order or fetch from broker."""
        cached = self._orders.get(order_id)
        if cached is not None:
            return cached
        order = self.broker.get_order(order_id)
        if order is not None:
            self._track_order(order)
        return order

    def sync_order(self, order_id: str) -> Optional[Order]:
        """Refresh order state from the broker."""
        previous = self._orders.get(order_id)
        order = self.broker.get_order(order_id)
        if order is None:
            return previous
        self._track_order(order)
        if (
            previous is not None
            and previous.filled_volume < order.filled_volume
            and self.on_trade is not None
        ):
            delta = order.filled_volume - previous.filled_volume
            trade = Trade(
                trade_id=str(uuid.uuid4()),
                order_id=order.order_id,
                symbol=order.symbol,
                side=order.side,
                price=order.price or 0.0,
                volume=delta,
                timestamp=_utcnow(),
            )
            self.on_trade(trade)
        self._audit("sync_order", {"order_id": order_id, "status": order.status.value})
        return order

    def get_all_orders(self) -> list[Order]:
        return list(self._orders.values())

    def get_account(self):
        return self.broker.get_account()

    def get_positions(self):
        return self.broker.get_positions()

    def get_trades(self) -> list[Trade]:
        if hasattr(self.broker, "get_trades"):
            return self.broker.get_trades()
        return []

    def get_orders_by_status(self, status: OrderStatus) -> list[Order]:
        return [o for o in self._orders.values() if o.status == status]

    def check_portfolio_risk(self, equity_history: list[dict]) -> list[RiskAction]:
        """Run portfolio-level risk checks against current broker account."""
        if self.risk_manager is None:
            return []
        account = self.broker.get_account()
        actions = self.risk_manager.check_portfolio(account, equity_history)
        for action in actions:
            self._audit("portfolio_risk", action.model_dump())
        return actions

    def _track_order(self, order: Order) -> None:
        self._orders[order.order_id] = order
        if order.client_order_id:
            self._client_order_index[order.client_order_id] = order.order_id

    def _create_rejected_order(self, request: OrderRequest, reason: str) -> Order:
        return Order(
            order_id=str(uuid.uuid4()),
            symbol=request.symbol,
            side=request.side,
            type=request.type,
            price=request.price,
            volume=request.volume,
            filled_volume=0.0,
            status=OrderStatus.REJECTED,
            timestamp=_utcnow(),
            client_order_id=request.client_order_id,
        )

    def _audit(self, action: str, details: dict) -> None:
        if self.audit_logger is not None:
            self.audit_logger.log("execution_engine", action, details)
