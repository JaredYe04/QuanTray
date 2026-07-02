"""Order management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from quantray.api.deps import AppState, get_state
from quantray.models import Order, OrderRequest

router = APIRouter(tags=["orders"])


@router.post("/order", response_model=Order, status_code=status.HTTP_201_CREATED)
def create_order(request: OrderRequest, state: AppState = Depends(get_state)) -> Order:
    return state.submit_order(request)


@router.get("/order/{order_id}", response_model=Order)
def get_order(order_id: str, state: AppState = Depends(get_state)) -> Order:
    order = state.broker.get_order(order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


@router.delete("/order/{order_id}", response_model=Order)
def cancel_order(order_id: str, state: AppState = Depends(get_state)) -> Order:
    try:
        return state.cancel_order(order_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found") from exc
