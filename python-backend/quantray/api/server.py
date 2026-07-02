"""FastAPI application factory and router wiring."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from quantray import __version__
from quantray.api.deps import get_app_state
from quantray.api.routes import account, alerts, backtest, health, history, logs, orders, strategies, trades
from quantray.api.routes._wave1_routes import wave1_routers
from quantray.api.routes.websocket import router as websocket_router
from quantray.config import get_settings
from quantray.services.app_log import setup_app_logging

logger = logging.getLogger(__name__)

LIVE_REFRESH_SECONDS = 60


async def _live_refresh_loop() -> None:
    await asyncio.sleep(3)
    while True:
        try:
            state = get_app_state()
            result = await asyncio.to_thread(state.live_runner.refresh_and_trade)
            if result.get("orders"):
                logger.info("Live strategy submitted %s orders", len(result["orders"]))
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Live refresh loop failed")
        await asyncio.sleep(LIVE_REFRESH_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.ensure_dirs()
    state = get_app_state()
    if state.session_factory is not None:
        setup_app_logging(state.session_factory)
    refresh_task = asyncio.create_task(_live_refresh_loop())
    yield
    refresh_task.cancel()
    try:
        await refresh_task
    except asyncio.CancelledError:
        pass
    state = get_app_state()
    await state.feed.stop_all()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api_prefix = "/api/v1"
    app.include_router(health.router, prefix=api_prefix)
    app.include_router(account.router, prefix=api_prefix)
    app.include_router(orders.router, prefix=api_prefix)
    app.include_router(trades.router, prefix=api_prefix)
    app.include_router(history.router, prefix=api_prefix)
    app.include_router(backtest.router, prefix=api_prefix)
    app.include_router(strategies.router, prefix=api_prefix)
    app.include_router(alerts.router, prefix=api_prefix)
    app.include_router(logs.router, prefix=api_prefix)
    for route in wave1_routers:
        app.include_router(route, prefix=api_prefix)
    app.include_router(websocket_router)

    return app


app = create_app()
