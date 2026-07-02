"""Trade history endpoints."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query

from quantray.api.deps import AppState, get_state
from quantray.db.repository import SimulatedAccountRepository
from quantray.models import Trade

router = APIRouter(tags=["trades"])


@router.get("/trades", response_model=list[Trade])
def list_trades(
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
    limit: int = Query(default=2000, ge=1, le=5000),
    state: AppState = Depends(get_state),
) -> list[Trade]:
    account_id = state.account_manager.active_account_id
    factory = getattr(state, "session_factory", None)
    if factory is not None and account_id is not None:
        with factory() as session:
            db_trades = SimulatedAccountRepository(session).list_trades(
                account_id,
                start=start,
                end=end,
                limit=limit,
            )
        if db_trades:
            return db_trades
    live = state.broker.get_trades()
    if start is None and end is None:
        return live
    filtered: list[Trade] = []
    for trade in live:
        ts = trade.timestamp
        if start is not None and ts < start:
            continue
        if end is not None and ts > end:
            continue
        filtered.append(trade)
    return filtered[:limit]
