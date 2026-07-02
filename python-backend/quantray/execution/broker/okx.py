"""OKX testnet broker adapter stub."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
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


class OKXBrokerAdapter(BaseBrokerAdapter):
    """OKX demo/testnet REST stub."""

    name = "okx"

    def __init__(
        self,
        api_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        passphrase: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 30.0,
    ) -> None:
        self.api_key = api_key or os.getenv("OKX_API_KEY", "")
        self.secret_key = secret_key or os.getenv("OKX_SECRET_KEY", "")
        self.passphrase = passphrase or os.getenv("OKX_PASSPHRASE", "")
        self.base_url = base_url or os.getenv(
            "OKX_BASE_URL", "https://www.okx.com"
        )
        self._client = httpx.Client(base_url=self.base_url, timeout=timeout)
        self._tick_callbacks: list[Callable[[Tick], None]] = []

    def _configured(self) -> bool:
        return bool(self.api_key and self.secret_key and self.passphrase)

    def _sign(self, method: str, path: str, body: str, timestamp: str) -> str:
        message = f"{timestamp}{method}{path}{body}"
        digest = hmac.new(
            self.secret_key.encode(),
            message.encode(),
            hashlib.sha256,
        ).digest()
        return base64.b64encode(digest).decode()

    def _request(self, method: str, path: str, payload: Optional[dict[str, Any]] = None) -> Any:
        body = json.dumps(payload) if payload else ""
        timestamp = _utcnow().strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        headers = {
            "OK-ACCESS-KEY": self.api_key,
            "OK-ACCESS-SIGN": self._sign(method, path, body, timestamp),
            "OK-ACCESS-TIMESTAMP": timestamp,
            "OK-ACCESS-PASSPHRASE": self.passphrase,
            "Content-Type": "application/json",
        }
        response = self._client.request(method, path, content=body or None, headers=headers)
        response.raise_for_status()
        result = response.json()
        if result.get("code") != "0":
            raise RuntimeError(result.get("msg", "OKX API error"))
        return result.get("data", [])

    def place_order(self, order: OrderRequest) -> Order:
        if not self._configured():
            raise RuntimeError("OKX API credentials are not configured")

        inst_id = order.symbol.replace("/", "-").upper()
        payload: dict[str, Any] = {
            "instId": inst_id,
            "tdMode": "cash",
            "side": order.side.value,
            "ordType": order.type.value,
            "sz": str(order.volume),
        }
        if order.type == OrderType.LIMIT and order.price is not None:
            payload["px"] = str(order.price)
        if order.client_order_id:
            payload["clOrdId"] = order.client_order_id

        data = self._request("POST", "/api/v5/trade/order", payload)
        item = data[0] if data else {}
        return Order(
            order_id=item.get("ordId", str(uuid.uuid4())),
            symbol=order.symbol,
            side=order.side,
            type=order.type,
            price=order.price,
            volume=order.volume,
            filled_volume=0.0,
            status=OrderStatus.SUBMITTED,
            timestamp=_utcnow(),
            exchange_id=item.get("ordId"),
            client_order_id=order.client_order_id,
        )

    def cancel_order(self, order_id: str) -> Order:
        if not self._configured():
            raise RuntimeError("OKX API credentials are not configured")

        data = self._request(
            "POST",
            "/api/v5/trade/cancel-order",
            {"ordId": order_id, "instId": "BTC-USDT"},
        )
        item = data[0] if data else {}
        existing = self.get_order(order_id)
        if existing:
            existing.status = OrderStatus.CANCELLED
            return existing
        return Order(
            order_id=order_id,
            symbol="BTC-USDT",
            side=OrderSide.BUY,
            type=OrderType.MARKET,
            volume=0.0,
            status=OrderStatus.CANCELLED,
            timestamp=_utcnow(),
            exchange_id=item.get("ordId"),
        )

    def get_order(self, order_id: str) -> Optional[Order]:
        if not self._configured():
            return None

        data = self._request(
            "GET",
            f"/api/v5/trade/order?ordId={order_id}&instId=BTC-USDT",
        )
        if not data:
            return None
        return self._parse_order(data[0])

    def get_positions(self) -> list[Position]:
        return self.get_account().positions

    def get_account(self) -> AccountInfo:
        if not self._configured():
            return AccountInfo(
                cash_balance=0.0,
                total_asset=0.0,
                positions=[],
                timestamp=_utcnow(),
            )

        data = self._request("GET", "/api/v5/account/balance")
        now = _utcnow()
        details = data[0].get("details", []) if data else []
        positions: list[Position] = []
        cash = 0.0
        for item in details:
            balance = float(item.get("cashBal", 0.0))
            ccy = item.get("ccy", "")
            if ccy == "USDT":
                cash = balance
            if balance > 0:
                positions.append(
                    Position(
                        symbol=ccy,
                        volume=balance,
                        avg_price=0.0,
                        updated_at=now,
                    )
                )
        total = float(data[0].get("totalEq", cash)) if data else cash
        return AccountInfo(
            cash_balance=cash,
            total_asset=total,
            positions=positions,
            timestamp=now,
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
            "live": OrderStatus.SUBMITTED,
            "partially_filled": OrderStatus.PARTIAL,
            "filled": OrderStatus.FILLED,
            "canceled": OrderStatus.CANCELLED,
        }
        side = OrderSide.BUY if data.get("side") == "buy" else OrderSide.SELL
        order_type = (
            OrderType.LIMIT if data.get("ordType") == "limit" else OrderType.MARKET
        )
        px = data.get("px")
        return Order(
            order_id=data.get("ordId", str(uuid.uuid4())),
            symbol=data.get("instId", ""),
            side=side,
            type=order_type,
            price=float(px) if px else None,
            volume=float(data.get("sz", 0.0)),
            filled_volume=float(data.get("fillSz", 0.0)),
            status=status_map.get(data.get("state", "live"), OrderStatus.SUBMITTED),
            timestamp=_utcnow(),
            exchange_id=data.get("ordId"),
            client_order_id=data.get("clOrdId"),
        )
