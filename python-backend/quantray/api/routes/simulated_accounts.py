"""Simulated account CRUD and export."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse

from quantray.api.deps import AppState, get_state
from quantray.models import SimulatedAccountCreate, SimulatedAccountSummary, SimulatedAccountUpdate

router = APIRouter(tags=["simulated-accounts"])


@router.get("/simulated-accounts", response_model=list[SimulatedAccountSummary])
def list_accounts(state: AppState = Depends(get_state)) -> list[SimulatedAccountSummary]:
    return state.account_manager.list_accounts()


@router.post("/simulated-accounts", response_model=SimulatedAccountSummary)
def create_account(
    payload: SimulatedAccountCreate,
    state: AppState = Depends(get_state),
) -> SimulatedAccountSummary:
    try:
        return state.account_manager.create_account(payload)
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/simulated-accounts/{account_id}", response_model=SimulatedAccountSummary)
def update_account(
    account_id: int,
    payload: SimulatedAccountUpdate,
    state: AppState = Depends(get_state),
) -> SimulatedAccountSummary:
    if not payload.name and payload.strategy_name is None and payload.strategy_params is None:
        raise HTTPException(status_code=400, detail="Nothing to update")
    result = state.account_manager.update_account(
        account_id,
        name=payload.name,
        strategy_name=payload.strategy_name,
        strategy_params=payload.strategy_params,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return result


@router.delete("/simulated-accounts/{account_id}", status_code=204)
def delete_account(account_id: int, state: AppState = Depends(get_state)) -> None:
    if not state.account_manager.delete_account(account_id):
        raise HTTPException(status_code=400, detail="Cannot delete account")


@router.post("/simulated-accounts/{account_id}/activate", response_model=SimulatedAccountSummary)
def activate_account(
    account_id: int,
    state: AppState = Depends(get_state),
) -> SimulatedAccountSummary:
    try:
        state.account_manager.switch_account(account_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    accounts = state.account_manager.list_accounts()
    result = next((a for a in accounts if a.id == account_id), None)
    if result is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return result


@router.get("/simulated-accounts/{account_id}/export")
def export_account(account_id: int, state: AppState = Depends(get_state)) -> PlainTextResponse:
    csv_data = state.account_manager.export_csv(account_id)
    if not csv_data:
        raise HTTPException(status_code=404, detail="Account not found")
    return PlainTextResponse(
        csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="account-{account_id}.csv"'},
    )
