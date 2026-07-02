"""Live data refresh and strategy execution endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from quantray.api.deps import AppState, get_state

router = APIRouter(tags=["live"])


@router.post("/live/refresh")
def refresh_live(state: AppState = Depends(get_state)) -> dict:
    return state.live_runner.refresh_and_trade()


@router.get("/live/status")
def live_status(state: AppState = Depends(get_state)) -> dict:
    return state.live_runner.status()
