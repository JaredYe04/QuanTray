"""Health check endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from quantray import __version__
from quantray.api.deps import AppState, get_state

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(state: AppState = Depends(get_state)) -> dict:
    return {
        "status": "ok",
        "service": state.settings.app_name,
        "version": __version__,
        "timestamp": datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
    }
