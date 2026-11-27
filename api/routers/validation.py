"""
FastAPI routers — Validation endpoint.
Deterministic Python checks: order facts + policy compliance.
No LLM involved — pure rule-based logic.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from api.data.orders import get_orders_dict
from api.data.policies import get_policies_by_intent

router = APIRouter(prefix="/validate", tags=["Validation"])

_ORDERS = get_orders_dict()


class ValidationRequest(BaseModel):
    ticket_id: str
    order_id: str | None
    intent: str
    claimed_status: str | None = None       # LLM-extracted claim about order status
    claimed_amount: float | None = None     # LLM-extracted claim about refund amount
    claimed_delivery_date: str | None = None  # ISO date string


class ValidationResponse(BaseModel):
    ticket_id: str
    order_facts_ok: bool
    policy_compliant: bool
    issues: list[str]
    recommendations: list[str]
    risk_flags: list[str]


def _parse_date(s: str | None) -> date | None:
    if not s:
        return None
    try:
        return date.fromisoformat(s)
    except ValueError:
        return None


@router.post("/", summary="Run deterministic validation on a classified ticket", response_model=ValidationResponse)
def validate_ticket(req: ValidationRequest) -> ValidationResponse:
    issues: list[str] = []
    recommendations: list[str] = []
    risk_flags: list[str] = []
    order_facts_ok = True
    policy_compliant = True

    # ── 1. Order lookup ────────────────────────────────────────────────
    if not req.order_id:
        issues.append("No order ID provided; cannot verify order facts.")
        order_facts_ok = False
        risk_flags.append("MISSING_ORDER_ID")
        order = None
    else:
        order = _ORDERS.get(req.order_id.upper())
        if not order:
            issues.append(f"Order '{req.order_id}' not found in system.")
            order_facts_ok = False
            risk_flags.append("UNKNOWN_ORDER_ID")

    # ── 2. Fact cross-checks (only when order exists) ──────────────────
    if order:
        # 2a. Status claim check
        if req.claimed_status and req.claimed_status != order["status"]:
            issues.append(
                f"Status mismatch: ticket claims '{req.claimed_status}', "
                f"system shows '{order['status']}'."
            )
            order_facts_ok = False
            risk_flags.append("STATUS_MISMATCH")

        # 2b. Delivery date claim check
        if req.claimed_delivery_date:
            claimed_dt = _parse_date(req.claimed_delivery_date)
            actual_dt = _parse_date(order.get("actual_delivery"))
            if claimed_dt and actual_dt and claimed_dt != actual_dt:
                issues.append(
                    f"Delivery date mismatch: ticket claims '{claimed_dt}', "
                    f"system shows '{actual_dt}'."
                )
                order_facts_ok = False
                risk_flags.append("DELIVERY_DATE_MISMATCH")

        # 2c. Claimed refund amount check
        if req.claimed_amount is not None:
            order_total = order["total_amount"]
            if req.claimed_amount > order_total * 1.05:  # 5 % tolerance
                issues.append(
                    f"Claimed refund amount ${req.claimed_amount:.2f} exceeds "
                    f"order total ${order_total:.2f}."
                )
                order_facts_ok = False
                risk_flags.append("AMOUNT_EXCEEDS_ORDER_TOTAL")

    # ── 3. Policy compliance checks ────────────────────────────────────
    if order:
        eligibility = order["refund_eligibility"]
        window_days = order["refund_window_days"]
        actual_delivery = _parse_date(order.get("actual_delivery"))
        today = date.today()

        if req.intent in ("refund_request", "return_request"):
            if eligibility == "ineligible":
                issues.append("Item is marked ineligible for refund/return per policy.")
                policy_compliant = False
                risk_flags.append("REFUND_INELIGIBLE")
            elif eligibility == "already_refunded":
                issues.append("A full refund has already been issued for this order.")
                policy_compliant = False
                risk_flags.append("ALREADY_REFUNDED")
            elif eligibility == "eligible" and actual_delivery:
                days_since = (today - actual_delivery).days
                if days_since > window_days:
                    issues.append(
                        f"Return window of {window_days} days expired "
                        f"({days_since} days since delivery)."
                    )
                    policy_compliant = False
                    risk_flags.append("RETURN_WINDOW_EXPIRED")
                elif days_since > window_days - 3:
                    recommendations.append(
                        f"Return window expires in {window_days - days_since} day(s). "
                        "Advise customer to act promptly."
                    )

        if req.intent == "order_cancellation":
            if order["status"] in ("shipped", "delivered", "refunded"):
                issues.append(
                    f"Order cannot be cancelled — current status is '{order['status']}'."
                )
                policy_compliant = False
                risk_flags.append("CANCELLATION_NOT_POSSIBLE")

        if req.intent == "delivery_inquiry" and order["status"] == "delivered":
            recommendations.append(
                "Order is marked as delivered. Advise customer to check with carrier "
                "or neighbours if item not received."
            )

    # ── 4. High-risk intent flags ──────────────────────────────────────
    HIGH_RISK = {"refund_request", "complaint_escalation", "policy_exception"}
    if req.intent in HIGH_RISK:
        risk_flags.append("HIGH_RISK_INTENT")
        recommendations.append("Route to human approval before sending any response.")

    # ── 5. Add generic recommendation when no issues ──────────────────
    if not issues and not recommendations:
        recommendations.append("All checks passed. Standard response may be sent.")

    return ValidationResponse(
        ticket_id=req.ticket_id,
        order_facts_ok=order_facts_ok,
        policy_compliant=policy_compliant,
        issues=issues,
        recommendations=recommendations,
        risk_flags=risk_flags,
    )
