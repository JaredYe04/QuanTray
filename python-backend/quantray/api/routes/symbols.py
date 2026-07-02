"""Symbol search and instrument metadata endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from quantray.api.deps import AppState, get_state
from quantray.models import InstrumentInfo, InstrumentUpdateRequest

router = APIRouter(tags=["symbols"])


def _require_sync(state: AppState):
    sync = getattr(state, "data_sync", None)
    if sync is None:
        raise HTTPException(status_code=503, detail="Data sync service not initialized")
    return sync


@router.get("/symbols", response_model=list[InstrumentInfo])
def list_symbols(
    search: str | None = Query(default=None),
    asset_class: str | None = Query(default=None),
    featured: bool = Query(default=False),
    tag: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    state: AppState = Depends(get_state),
) -> list[InstrumentInfo]:
    sync = _require_sync(state)
    return sync.search_symbols(
        search=search,
        asset_class=asset_class,
        featured=featured,
        tag=tag,
        limit=limit,
    )


@router.get("/symbols/{symbol}", response_model=InstrumentInfo)
def get_symbol(
    symbol: str,
    state: AppState = Depends(get_state),
) -> InstrumentInfo:
    sync = _require_sync(state)
    row = sync.get_instrument(symbol)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Instrument {symbol.upper()} not found")
    return row


@router.patch("/instruments/{symbol}", response_model=InstrumentInfo)
def update_instrument(
    symbol: str,
    body: InstrumentUpdateRequest,
    state: AppState = Depends(get_state),
) -> InstrumentInfo:
    sync = _require_sync(state)
    fields = body.model_dump(exclude_none=True)
    row = sync.update_instrument(symbol, **fields)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Instrument {symbol.upper()} not found")
    return row
