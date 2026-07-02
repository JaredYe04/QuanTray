"""Binance testnet broker adapter (ccxt-like interface via httpx)."""

from __future__ import annotations

import hashlib
import hmac
import os
import time
import uuid
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import urlencode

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


class BinanceBrokerAdapter(BaseBrokerAdapter):
    """Binance spot testnet stub with signed REST calls."""

    name = "binance"

    def __init__(
        self,
        api_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 30.0,
    ) -> None:
        self.api_key = api_key or os.getenv("BINANCE_API_KEY", "")
        self.secret_key = secret_key or os.getenv("BINANCE_SECRET_KEY", "")
        self.base_url = base_url or os.getenv(
            "BINANCE_BASE_URL", "https://testnet.binance.vision"
        )
        self._client = httpx.Client(base_url=self.base_url, timeout=timeout)
        self._tick_callbacks: list[Callable[[Tick], None]] = []

    def _configured(self) -> bool:
        return bool(self.api_key and self.secret_key)

    def _sign(self, params: dict[str, Any]) -> dict[str, Any]:
        params = dict(params)
        params["timestamp"] = int(time.time() * 1000)
        query = urlencode(params)
        signature = hmac.new(
            self.secret_key.encode(),
            query.encode(),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _headers(self) -> dict[str, str]:
        return {"X-MBX-APIKEY": self.api_key}

    def place_order(self, order: OrderRequest) -> Order:
        if not self._configured():
            raise RuntimeError("Binance API credentials are not configured")

        symbol = order.symbol.replace("/", "").upper()
        params: dict[str, Any] = {
            "symbol": symbol,
            "side": order.side.value.upper(),
            "type": order.type.value.upper(),
            "quantity": order.volume,
        }
        if order.type == OrderType.LIMIT and order.price is not None:
            params["price"] = order.price
            params["timeInForce"] = "GTC"
        if order.client_order_id:
            params["newClientOrderId"] = order.client_order_id

        signed = self._sign(params)
        response = self._client.post(
            "/api/v3/order",
            params=signed,
            headers=self._headers(),
        )
        response.raise_for_status()
        return self._parse_order(response.json())

    def cancel_order(self, order_id: str) -> Order:
        if not self._configured():
            raise RuntimeError("Binance API credentials are not configured")

        params = self._sign({"orderId": order_id, "symbol": "BTCUSDT"})
        response = self._client.delete(
            "/api/v3/order",
            params=params,
            headers=self._headers(),
        )
        response.raise_for_status()
        return self._parse_order(response.json())

    def get_order(self, order_id: str) -> Optional[Order]:
        if not self._configured():
            return None

        params = self._sign({"orderId": order_id, "symbol": "BTCUSDT"})
        response = self._client.get(
            "/api/v3/order",
            params=params,
            headers=self._headers(),
        )
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return self._parse_order(response.json())

    def get_positions(self) -> list[Position]:
        account = self.get_account()
        return account.positions

    def get_account(self) -> AccountInfo:
        if not self._configured():
            return AccountInfo(
                cash_balance=0.0,
                total_asset=0.0,
                positions=[],
                timestamp=_utcnow(),
            )

        params = self._sign({})
        response = self._client.get(
            "/api/v3/account",
            params=params,
            headers=self._headers(),
        )
        response.raise_for_status()
        data = response.json()
        now = _utcnow()
        positions: list[Position] = []
        for balance in data.get("balances", []):
            free = float(balance.get("free", 0.0))
            locked = float(balance.get("locked", 0.0))
            total = free + locked
            if total <= 0:
                continue
            asset = balance["asset"]
            positions.append(
                Position(
                    symbol=asset,
                    volume=total,
                    avg_price=0.0,
                    updated_at=now,
                )
            )

        usdt = next((p for p in positions if p.symbol == "USDT"), None)
        cash = usdt.volume if usdt else 0.0
        return AccountInfo(
            cash_balance=cash,
            total_asset=cash,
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
            "NEW": OrderStatus.SUBMITTED,
            "PARTIALLY_FILLED": OrderStatus.PARTIAL,
            "FILLED": OrderStatus.FILLED,
            "CANCELED": OrderStatus.CANCELLED,
            "REJECTED": OrderStatus.REJECTED,
            "EXPIRED": OrderStatus.CANCELLED,
        }
        side = OrderSide.BUY if data.get("side", "BUY") == "BUY" else OrderSide.SELL
        order_type = (
            OrderType.LIMIT if data.get("type", "MARKET") == "LIMIT" else OrderType.MARKET
        )
        price_raw = data.get("price")
        executed = float(data.get("executedQty", 0.0))
        orig_qty = float(data.get("origQty", 0.0))

        return Order(
            order_id=str(data.get("orderId", uuid.uuid4())),
            symbol=data.get("symbol", ""),
            side=side,
            type=order_type,
            price=float(price_raw) if price_raw else None,
            volume=orig_qty,
            filled_volume=executed,
            status=status_map.get(data.get("status", "NEW"), OrderStatus.SUBMITTED),
            timestamp=_utcnow(),
            exchange_id=str(data.get("orderId", "")),
            client_order_id=data.get("clientOrderId"),
        )
