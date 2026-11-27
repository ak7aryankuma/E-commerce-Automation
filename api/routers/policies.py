"""
FastAPI routers — Policies endpoint.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from api.data.policies import get_policies_by_intent, get_policies_dict
from api.models.schemas import Policy

router = APIRouter(prefix="/policies", tags=["Policies"])

_POLICIES = get_policies_dict()


@router.get("/", summary="List all policies")
def list_policies(
    category: str | None = Query(None, description="Filter by category"),
    intent: str | None = Query(None, description="Filter by applicable intent"),
) -> dict:
    policies = list(_POLICIES.values())
    if category:
        policies = [p for p in policies if p["category"] == category]
    if intent:
        policies = [p for p in policies if intent in p.get("applies_to", [])]
    return {"policies": policies, "count": len(policies)}


@router.get("/{policy_id}", summary="Get a single policy by ID", response_model=Policy)
def get_policy(policy_id: str) -> dict:
    policy = _POLICIES.get(policy_id.upper())
    if not policy:
        raise HTTPException(status_code=404, detail=f"Policy '{policy_id}' not found.")
    return policy


@router.get("/intent/{intent}", summary="Get all policies applicable to an intent")
def policies_for_intent(intent: str) -> dict:
    results = get_policies_by_intent(intent)
    return {"intent": intent, "policies": results, "count": len(results)}
