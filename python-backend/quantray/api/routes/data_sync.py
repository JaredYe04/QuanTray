"""Manual data sync endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from quantray.api.deps import AppState, get_state
from quantray.models import DataSyncResponse
from quantray.utils.datetime_utils import normalize_dt

router = APIRouter(tags=["data"])

INTRADAY = {"1m", "5m"}


class DataSyncRequest(BaseModel):
    symbol: str = Field(..., min_length=1)
    interval: str = "1d"
    start: datetime | None = None
    end: datetime | None = None
    full: bool = False


@router.post("/data/sync", response_model=DataSyncResponse)
def sync_data(
    body: DataSyncRequest,
    state: AppState = Depends(get_state),
) -> DataSyncResponse:
    sync = getattr(state, "data_sync", None)
    if sync is None:
        raise HTTPException(status_code=503, detail="Data sync service not initialized")

    end_dt = normalize_dt(body.end) or datetime.now(timezone.utc).replace(tzinfo=None)
    start_dt = normalize_dt(body.start) or (end_dt - timedelta(days=365))

    use_full = body.full
    if use_full is False and body.interval not in INTRADAY and body.start is None:
        use_full = True

    result = sync.sync_bars(
        body.symbol,
        body.interval,
        start_dt,
        end_dt,
        full=use_full,
    )
    return DataSyncResponse(
        symbol=result.symbol,
        interval=result.interval,
        bars_synced=result.bars_synced,
        source=result.source,
    )
