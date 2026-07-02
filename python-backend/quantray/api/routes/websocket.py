"""WebSocket endpoint for market data and order updates."""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from quantray.api.deps import get_app_state
from quantray.models import Tick

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await websocket.accept()
    state = get_app_state()
    subscriptions: set[str] = set()
    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()

    async def on_tick(tick: Tick) -> None:
        await queue.put({"type": "tick", "data": tick.model_dump(mode="json")})

    async def broadcast_orders() -> None:
        seen = {o.order_id: o.status for o in state.broker.get_orders()}
        while True:
            await asyncio.sleep(2.0)
            for order in state.broker.get_orders():
                previous = seen.get(order.order_id)
                if previous != order.status:
                    seen[order.order_id] = order.status
                    await queue.put(
                        {"type": "order_update", "data": order.model_dump(mode="json")}
                    )

    async def sender() -> None:
        while True:
            message = await queue.get()
            await websocket.send_text(json.dumps(message, default=str))

    sender_task = asyncio.create_task(sender())
    order_task = asyncio.create_task(broadcast_orders())

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({"type": "error", "message": "Invalid JSON"}))
                continue

            action = payload.get("action")
            symbol = str(payload.get("symbol", "")).upper()

            if action == "subscribe" and symbol:
                if symbol not in subscriptions:
                    subscriptions.add(symbol)
                    state.feed.subscribe(symbol, on_tick)
                    end = datetime.now(timezone.utc).replace(tzinfo=None)
                    start = end - timedelta(days=30)
                    bars = state.storage.get_history(symbol, "1d", start, end)
                    await state.feed.start_symbol(symbol, bars)
                await websocket.send_text(
                    json.dumps({"type": "subscribed", "symbol": symbol})
                )
            elif action == "unsubscribe" and symbol:
                subscriptions.discard(symbol)
                state.feed.unsubscribe(symbol, on_tick)
                await state.feed.stop_symbol(symbol)
                await websocket.send_text(
                    json.dumps({"type": "unsubscribed", "symbol": symbol})
                )
            elif action == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
            else:
                await websocket.send_text(
                    json.dumps({"type": "error", "message": "Unknown action or missing symbol"})
                )
    except WebSocketDisconnect:
        logger.debug("WebSocket client disconnected")
    finally:
        sender_task.cancel()
        order_task.cancel()
        for symbol in subscriptions:
            state.feed.unsubscribe(symbol, on_tick)
            await state.feed.stop_symbol(symbol)
        for task in (sender_task, order_task):
            try:
                await task
            except asyncio.CancelledError:
                pass
