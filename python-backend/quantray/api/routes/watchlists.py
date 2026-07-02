"""Watchlist CRUD endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from quantray.api.deps import AppState, get_state
from quantray.db.repository import InstrumentRepository, WatchlistRepository
from quantray.models import WatchlistResponse

router = APIRouter(tags=["watchlists"])


class WatchlistCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)


class WatchlistRenameRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)


class WatchlistSymbolRequest(BaseModel):
    symbol: str = Field(..., min_length=1)


class WatchlistReorderRequest(BaseModel):
    symbols: list[str] = Field(..., min_length=1)


class WatchlistSymbolActionRequest(BaseModel):
    symbol: str = Field(..., min_length=1)
    action: str = Field(..., pattern="^(up|down|top|pin|unpin)$")


def _require_session_factory(state: AppState):
    factory = getattr(state, "session_factory", None)
    if factory is None:
        raise HTTPException(status_code=503, detail="Database session not initialized")
    return factory


def _to_response(wl) -> WatchlistResponse:
    items = sorted(
        wl.items,
        key=lambda i: (-int(i.pinned or 0), i.sort_order, i.symbol),
    )
    return WatchlistResponse(
        id=wl.id,
        name=wl.name,
        symbols=[item.symbol for item in items],
    )


def _ensure_instrument(state: AppState, symbol: str) -> None:
    sync = getattr(state, "data_sync", None)
    if sync is not None:
        sync.ensure_instrument(symbol)


@router.get("/watchlists", response_model=list[WatchlistResponse])
def list_watchlists(state: AppState = Depends(get_state)) -> list[WatchlistResponse]:
    factory = _require_session_factory(state)
    with factory() as session:
        rows = WatchlistRepository(session).list_all()
        return [_to_response(wl) for wl in rows]


@router.post("/watchlists", response_model=WatchlistResponse, status_code=201)
def create_watchlist(
    body: WatchlistCreateRequest,
    state: AppState = Depends(get_state),
) -> WatchlistResponse:
    factory = _require_session_factory(state)
    with factory() as session:
        wl = WatchlistRepository(session).create(body.name)
        return _to_response(wl)


@router.patch("/watchlists/{watchlist_id}", response_model=WatchlistResponse)
def rename_watchlist(
    watchlist_id: int,
    body: WatchlistRenameRequest,
    state: AppState = Depends(get_state),
) -> WatchlistResponse:
    factory = _require_session_factory(state)
    with factory() as session:
        wl = WatchlistRepository(session).rename(watchlist_id, body.name)
        if wl is None:
            raise HTTPException(status_code=404, detail="Watchlist not found")
        return _to_response(wl)


@router.delete("/watchlists/{watchlist_id}", status_code=204)
def delete_watchlist(
    watchlist_id: int,
    state: AppState = Depends(get_state),
) -> None:
    factory = _require_session_factory(state)
    with factory() as session:
        deleted = WatchlistRepository(session).delete(watchlist_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Watchlist not found")


@router.post("/watchlists/{watchlist_id}/symbols", response_model=WatchlistResponse)
def add_watchlist_symbol(
    watchlist_id: int,
    body: WatchlistSymbolRequest,
    state: AppState = Depends(get_state),
) -> WatchlistResponse:
    _ensure_instrument(state, body.symbol)
    factory = _require_session_factory(state)
    with factory() as session:
        InstrumentRepository(session).upsert(body.symbol.upper(), name_en=body.symbol.upper())
        wl = WatchlistRepository(session).add_symbol(watchlist_id, body.symbol)
        if wl is None:
            raise HTTPException(status_code=404, detail="Watchlist not found")
        return _to_response(wl)


@router.delete("/watchlists/{watchlist_id}/symbols/{symbol}", status_code=204)
def remove_watchlist_symbol(
    watchlist_id: int,
    symbol: str,
    state: AppState = Depends(get_state),
) -> None:
    factory = _require_session_factory(state)
    with factory() as session:
        removed = WatchlistRepository(session).remove_symbol(watchlist_id, symbol)
        if not removed:
            raise HTTPException(status_code=404, detail="Watchlist item not found")


@router.put("/watchlists/{watchlist_id}/symbols/order", response_model=WatchlistResponse)
def reorder_watchlist(
    watchlist_id: int,
    body: WatchlistReorderRequest,
    state: AppState = Depends(get_state),
) -> WatchlistResponse:
    factory = _require_session_factory(state)
    with factory() as session:
        wl = WatchlistRepository(session).reorder_symbols(watchlist_id, body.symbols)
        if wl is None:
            raise HTTPException(status_code=404, detail="Watchlist not found")
        return _to_response(wl)


@router.post("/watchlists/{watchlist_id}/symbols/action", response_model=WatchlistResponse)
def watchlist_symbol_action(
    watchlist_id: int,
    body: WatchlistSymbolActionRequest,
    state: AppState = Depends(get_state),
) -> WatchlistResponse:
    factory = _require_session_factory(state)
    with factory() as session:
        wl = WatchlistRepository(session).apply_symbol_action(
            watchlist_id, body.symbol, body.action
        )
        if wl is None:
            raise HTTPException(status_code=404, detail="Watchlist not found")
        return _to_response(wl)
