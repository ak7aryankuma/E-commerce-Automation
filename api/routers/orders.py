"""
FastAPI routers — Orders endpoint.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from api.data.orders import get_orders_dict
from api.models.schemas import Order

router = APIRouter(prefix="/orders", tags=["Orders"])

_ORDERS = get_orders_dict()


@router.get("/", summary="List all mock orders (IDs only)")
def list_orders() -> dict:
    return {"order_ids": list(_ORDERS.keys()), "count": len(_ORDERS)}


@router.get("/{order_id}", summary="Get a single order by ID", response_model=Order)
def get_order(order_id: str) -> dict:
    order = _ORDERS.get(order_id.upper())
    if not order:
        raise HTTPException(status_code=404, detail=f"Order '{order_id}' not found.")
    return order


@router.get("/{order_id}/refund-eligibility", summary="Check refund eligibility for an order")
def get_refund_eligibility(order_id: str) -> dict:
    order = _ORDERS.get(order_id.upper())
    if not order:
        raise HTTPException(status_code=404, detail=f"Order '{order_id}' not found.")
    return {
        "order_id": order["order_id"],
        "status": order["status"],
        "refund_eligibility": order["refund_eligibility"],
        "refund_window_days": order["refund_window_days"],
        "notes": order["notes"],
    }
