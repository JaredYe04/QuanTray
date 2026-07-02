"""Alpaca paper-trading broker adapter."""

from __future__ import annotations

import os
import uuid
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from quantray.execution.broker.base import BaseBrokerAdapter
from quantray.models import (
    AccountInfo,
    Order,
    OrderRequest,
    OrderSide,
    OrderStatus,
    OrderType,
    Position,
    Tick,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AlpacaBrokerAdapter(BaseBrokerAdapter):
    """Routes orders to Alpaca's paper trading API."""

    name = "alpaca"

    def __init__(
        self,
        api_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 30.0,
    ) -> None:
        self.api_key = api_key or os.getenv("ALPACA_API_KEY", "")
        self.secret_key = secret_key or os.getenv("ALPACA_SECRET_KEY", "")
        self.base_url = base_url or os.getenv(
            "ALPACA_BASE_URL", "https://paper-api.alpaca.markets"
        )
        self._client = httpx.Client(
            base_url=self.base_url,
            headers={
                "APCA-API-KEY-ID": self.api_key,
                "APCA-API-SECRET-KEY": self.secret_key,
            },
            timeout=timeout,
        )
        self._tick_callbacks: list[Callable[[Tick], None]] = []

    def _configured(self) -> bool:
        return bool(self.api_key and self.secret_key)

    def place_order(self, order: OrderRequest) -> Order:
        if not self._configured():
            raise RuntimeError("Alpaca API credentials are not configured")

        payload: dict[str, Any] = {
            "symbol": order.symbol,
            "qty": str(order.volume),
            "side": order.side.value,
            "type": order.type.value,
            "time_in_force": "gtc",
        }
        if order.client_order_id:
            payload["client_order_id"] = order.client_order_id
        if order.type == OrderType.LIMIT and order.price is not None:
            payload["limit_price"] = str(order.price)

        response = self._client.post("/v2/orders", json=payload)
        response.raise_for_status()
        data = response.json()
        return self._parse_order(data)

    def cancel_order(self, order_id: str) -> Order:
        if not self._configured():
            raise RuntimeError("Alpaca API credentials are not configured")

        response = self._client.delete(f"/v2/orders/{order_id}")
        response.raise_for_status()
        data = response.json()
        return self._parse_order(data)

    def get_order(self, order_id: str) -> Optional[Order]:
        if not self._configured():
            return None

        response = self._client.get(f"/v2/orders/{order_id}")
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return self._parse_order(response.json())

    def get_positions(self) -> list[Position]:
        if not self._configured():
            return []

        response = self._client.get("/v2/positions")
        response.raise_for_status()
        now = _utcnow()
        positions: list[Position] = []
        for item in response.json():
            positions.append(
                Position(
                    symbol=item["symbol"],
                    volume=float(item["qty"]),
                    avg_price=float(item["avg_entry_price"]),
                    pnl=float(item.get("unrealized_pl", 0.0)),
                    realized_pnl=float(item.get("realized_pl", 0.0)),
                    updated_at=now,
                )
            )
        return positions

    def get_account(self) -> AccountInfo:
        if not self._configured():
            return AccountInfo(
                cash_balance=0.0,
                total_asset=0.0,
                positions=[],
                timestamp=_utcnow(),
            )

        response = self._client.get("/v2/account")
        response.raise_for_status()
        data = response.json()
        return AccountInfo(
            cash_balance=float(data.get("cash", 0.0)),
            total_asset=float(data.get("equity", 0.0)),
            positions=self.get_positions(),
            timestamp=_utcnow(),
        )

    def subscribe_market_data(
        self,
        symbols: list[str],
        callback: Callable[[Tick], None],
    ) -> None:
        self._tick_callbacks.append(callback)
        _ = symbols

    def close(self) -> None:
        self._client.close()

    def _parse_order(self, data: dict[str, Any]) -> Order:
        status_map = {
            "new": OrderStatus.SUBMITTED,
            "accepted": OrderStatus.SUBMITTED,
            "pending_new": OrderStatus.PENDING,
            "partially_filled": OrderStatus.PARTIAL,
            "filled": OrderStatus.FILLED,
            "canceled": OrderStatus.CANCELLED,
            "rejected": OrderStatus.REJECTED,
        }
        side = OrderSide(data["side"])
        order_type = OrderType(data["type"])
        limit_price = data.get("limit_price")
        filled_qty = float(data.get("filled_qty", 0.0))
        qty = float(data.get("qty", 0.0))
        ts_raw = data.get("created_at") or data.get("submitted_at")
        timestamp = (
            datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
            if ts_raw
            else _utcnow()
        )

        return Order(
            order_id=data.get("id", str(uuid.uuid4())),
            symbol=data["symbol"],
            side=side,
            type=order_type,
            price=float(limit_price) if limit_price else None,
            volume=qty,
            filled_volume=filled_qty,
            status=status_map.get(data.get("status", "new"), OrderStatus.SUBMITTED),
            timestamp=timestamp,
            exchange_id=data.get("id"),
            client_order_id=data.get("client_order_id"),
        )
