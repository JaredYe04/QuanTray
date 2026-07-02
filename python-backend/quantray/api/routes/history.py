"""Historical market data endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query

from quantray.utils.datetime_utils import normalize_dt

from quantray.api.deps import AppState, get_state
from quantray.models import Bar

router = APIRouter(tags=["history"])


@router.get("/history", response_model=list[Bar])
def get_history(
    symbol: str = Query(..., min_length=1),
    interval: str = Query("1d"),
    start: datetime | None = Query(None),
    end: datetime | None = Query(None),
    refresh: bool = Query(False),
    state: AppState = Depends(get_state),
) -> list[Bar]:
    end_dt = normalize_dt(end) or datetime.now(timezone.utc).replace(tzinfo=None)
    start_dt = normalize_dt(start) or (end_dt - timedelta(days=365))
    return state.storage.get_history(
        symbol, interval, start_dt, end_dt, refresh=refresh
    )
