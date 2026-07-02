"""User layout endpoints (featured symbol order)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from quantray.api.deps import AppState, get_state
from quantray.db.layout_repository import UserLayoutRepository

router = APIRouter(tags=["layout"])

FEATURED_KEY = "featured_order"


class SymbolOrderRequest(BaseModel):
    symbols: list[str] = Field(default_factory=list)


def _session(state: AppState):
    factory = getattr(state, "session_factory", None)
    if factory is None:
        raise HTTPException(status_code=503, detail="Database not initialized")
    return factory()


@router.get("/layout/featured", response_model=list[str])
def get_featured_order(state: AppState = Depends(get_state)) -> list[str]:
    with _session(state) as session:
        return UserLayoutRepository(session).get_list(FEATURED_KEY)


@router.put("/layout/featured", response_model=list[str])
def set_featured_order(
    body: SymbolOrderRequest,
    state: AppState = Depends(get_state),
) -> list[str]:
    with _session(state) as session:
        return UserLayoutRepository(session).set_list(FEATURED_KEY, body.symbols)
