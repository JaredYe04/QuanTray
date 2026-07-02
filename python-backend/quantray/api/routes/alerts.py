"""Alert and audit endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from quantray.api.deps import AppState, get_state
from quantray.models import AlertEvent, AuditLogEntry

router = APIRouter(tags=["alerts"])


@router.get("/alerts", response_model=list[AlertEvent])
def list_alerts(
    level: str | None = Query(default=None),
    category: str | None = Query(default=None),
    limit: int | None = Query(default=100),
    state: AppState = Depends(get_state),
) -> list[AlertEvent]:
    return state.alerts.get_alerts(level=level, category=category, limit=limit)


@router.get("/audit", response_model=list[AuditLogEntry])
def list_audit(
    source: str | None = Query(default=None),
    action: str | None = Query(default=None),
    limit: int | None = Query(default=200),
    state: AppState = Depends(get_state),
) -> list[AuditLogEntry]:
    return state.audit.get_entries(source=source, action=action, limit=limit)
