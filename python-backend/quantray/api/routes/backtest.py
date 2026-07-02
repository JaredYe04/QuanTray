"""Backtest endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from quantray.api.deps import AppState, get_state
from quantray.models import BacktestConfig, BacktestResult

router = APIRouter(tags=["backtest"])


@router.post("/backtest", response_model=BacktestResult)
async def run_backtest(
    config: BacktestConfig,
    state: AppState = Depends(get_state),
) -> BacktestResult:
    try:
        return await state.run_backtest(config)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
