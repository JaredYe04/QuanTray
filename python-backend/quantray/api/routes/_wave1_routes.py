"""Wave 1 route bundle for main agent to merge into server.py.

Usage in server.py::

    from quantray.api.routes._wave1_routes import wave1_routers

    for route in wave1_routers:
        app.include_router(route, prefix=api_prefix)
"""

from __future__ import annotations

from fastapi import APIRouter

from quantray.api.routes import data_sync, layout, live, quote, simulated_accounts, symbols, watchlists

wave1_routers: list[APIRouter] = [
    symbols.router,
    quote.router,
    data_sync.router,
    watchlists.router,
    simulated_accounts.router,
    layout.router,
    live.router,
]

__all__ = ["wave1_routers"]
