"""Application log endpoints."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse

from quantray.api.deps import AppState, get_state
from quantray.db.repository import AppLogRepository
from quantray.models import AppLogEntry

router = APIRouter(tags=["logs"])


def _rows_to_entries(rows) -> list[AppLogEntry]:
    return [
        AppLogEntry(
            id=row.id,
            level=row.level,
            logger=row.logger,
            message=row.message,
            timestamp=row.timestamp,
        )
        for row in rows
    ]


@router.get("/logs", response_model=list[AppLogEntry])
def list_logs(
    level: str | None = Query(default=None),
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
    limit: int = Query(default=500, ge=1, le=5000),
    state: AppState = Depends(get_state),
) -> list[AppLogEntry]:
    factory = getattr(state, "session_factory", None)
    if factory is None:
        return []
    with factory() as session:
        rows = AppLogRepository(session).list(
            level=level,
            start=start,
            end=end,
            limit=limit,
        )
    return _rows_to_entries(rows)


@router.get("/logs/export")
def export_logs(
    level: str | None = Query(default=None),
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
    limit: int = Query(default=5000, ge=1, le=10000),
    state: AppState = Depends(get_state),
) -> PlainTextResponse:
    factory = getattr(state, "session_factory", None)
    if factory is None:
        return PlainTextResponse("", media_type="text/plain; charset=utf-8")
    with factory() as session:
        rows = AppLogRepository(session).list(
            level=level,
            start=start,
            end=end,
            limit=limit,
        )
    lines = [
        f"{row.timestamp.isoformat()} [{row.level}] {row.logger}: {row.message}"
        for row in reversed(rows)
    ]
    body = "\n".join(lines)
    return PlainTextResponse(body, media_type="text/plain; charset=utf-8")
