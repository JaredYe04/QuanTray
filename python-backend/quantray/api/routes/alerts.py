"""Alert endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from quantray.api.deps import AppState, get_state
from quantray.models import AlertEvent

router = APIRouter(tags=["alerts"])


@router.get("/alerts", response_model=list[AlertEvent])
def list_alerts(state: AppState = Depends(get_state)) -> list[AlertEvent]:
    try:
        from quantray.risk.alerts import AlertManager

        return AlertManager.instance().list_alerts()
    except ImportError:
        return state.broker.get_alerts()
