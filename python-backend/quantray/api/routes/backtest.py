"""Backtest endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from quantray.api.deps import AppState, get_state
from quantray.models import BacktestConfig, BacktestResult

router = APIRouter(tags=["backtest"])


@router.post("/backtest", response_model=BacktestResult)
async def run_backtest(
    config: BacktestConfig,
    state: AppState = Depends(get_state),
) -> BacktestResult:
    return await state.run_backtest(config)
