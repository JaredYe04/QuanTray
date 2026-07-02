"""Account and position endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query

from quantray.api.deps import AppState, get_state
from quantray.db.repository import AccountSnapshotRepository
from quantray.models import AccountInfo, EquitySnapshot, Position

router = APIRouter(tags=["account"])


@router.get("/account", response_model=AccountInfo)
def get_account(state: AppState = Depends(get_state)) -> AccountInfo:
    account = state.broker.get_account()
    state.record_account_snapshot(account)
    return state.account_manager.enrich_account(account)


@router.get("/positions", response_model=list[Position])
def get_positions(state: AppState = Depends(get_state)) -> list[Position]:
    return state.broker.get_positions()


@router.get("/account/equity-history", response_model=list[EquitySnapshot])
def get_equity_history(
    start: datetime | None = Query(None),
    end: datetime | None = Query(None),
    state: AppState = Depends(get_state),
) -> list[EquitySnapshot]:
    end_dt = end or datetime.now(timezone.utc).replace(tzinfo=None)
    start_dt = start or (end_dt - timedelta(days=365))
    account_id = state.account_manager.active_account_id
    factory = getattr(state, "session_factory", None)
    if factory is None:
        return []
    with factory() as session:
        rows = AccountSnapshotRepository(session).list_range(start_dt, end_dt, account_id)
    if not rows:
        account = state.broker.get_account()
        return [
            EquitySnapshot(
                timestamp=end_dt,
                total_asset=account.total_asset,
                cash_balance=account.cash_balance,
                unrealized_pnl=sum(p.pnl for p in account.positions),
            )
        ]
    return [
        EquitySnapshot(
            timestamp=row.timestamp,
            total_asset=row.total_asset,
            cash_balance=row.cash_balance,
            unrealized_pnl=row.unrealized_pnl,
        )
        for row in rows
    ]
