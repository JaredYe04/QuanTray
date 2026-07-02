"""Trade history endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from quantray.api.deps import AppState, get_state
from quantray.models import Trade

router = APIRouter(tags=["trades"])


@router.get("/trades", response_model=list[Trade])
def list_trades(state: AppState = Depends(get_state)) -> list[Trade]:
    return state.broker.get_trades()
