"""FastAPI application factory and router wiring."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from quantray import __version__
from quantray.api.deps import get_app_state
from quantray.api.routes import account, alerts, backtest, health, history, orders, strategies, trades
from quantray.api.routes.websocket import router as websocket_router
from quantray.config import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.ensure_dirs()
    get_app_state()
    yield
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
    app.include_router(websocket_router)

    return app


app = create_app()
