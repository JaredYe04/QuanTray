"""Strategy catalog endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from quantray.api.deps import AppState, get_state
from quantray.models import StrategyMeta

router = APIRouter(tags=["strategies"])


@router.get("/strategies", response_model=list[StrategyMeta])
def list_strategies(state: AppState = Depends(get_state)) -> list[StrategyMeta]:
    try:
        from quantray.strategies.registry import StrategyRegistry

        registry = StrategyRegistry()
        return registry.list_strategies()
    except ImportError:
        return state.broker.get_strategies()
