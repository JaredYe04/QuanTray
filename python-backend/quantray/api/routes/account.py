"""Account and position endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from quantray.api.deps import AppState, get_state
from quantray.models import AccountInfo, Position

router = APIRouter(tags=["account"])


@router.get("/account", response_model=AccountInfo)
def get_account(state: AppState = Depends(get_state)) -> AccountInfo:
    return state.broker.get_account()


@router.get("/positions", response_model=list[Position])
def get_positions(state: AppState = Depends(get_state)) -> list[Position]:
    return state.broker.get_positions()
