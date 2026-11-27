"""
Pydantic schemas for the FastAPI support service.
All IDs are synthetic — no real customer data.
"""
from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class OrderStatus(str, Enum):
    pending       = "pending"
    processing    = "processing"
    shipped       = "shipped"
    delivered     = "delivered"
    cancelled     = "cancelled"
    refunded      = "refunded"
    partially_refunded = "partially_refunded"


class RefundEligibility(str, Enum):
    eligible          = "eligible"
    ineligible        = "ineligible"
    requires_review   = "requires_review"
    already_refunded  = "already_refunded"


class TicketIntent(str, Enum):
    delivery_inquiry    = "delivery_inquiry"
    return_request      = "return_request"
    refund_request      = "refund_request"
    damaged_item        = "damaged_item"
    complaint           = "complaint"
    complaint_escalation = "complaint_escalation"
    policy_question     = "policy_question"
    policy_exception    = "policy_exception"
    order_cancellation  = "order_cancellation"
    product_inquiry     = "product_inquiry"
    other               = "other"
    unknown             = "unknown"


class RiskLevel(str, Enum):
    low      = "low"
    medium   = "medium"
    high     = "high"
    critical = "critical"


# ---------------------------------------------------------------------------
# Order models
# ---------------------------------------------------------------------------

class OrderItem(BaseModel):
    sku:         str
    name:        str
    quantity:    int
    unit_price:  float
    returnable:  bool = True


class Order(BaseModel):
    order_id:           str
    customer_ref:       str    = Field(description="Anonymised customer reference, no PII")
    status:             OrderStatus
    placed_date:        date
    estimated_delivery: Optional[date] = None
    actual_delivery:    Optional[date] = None
    shipping_carrier:   str
    tracking_number:    str
    items:              list[OrderItem]
    total_amount:       float
    currency:           str = "USD"
    refund_eligibility: RefundEligibility
    refund_window_days: int  = 30
    notes:              str  = ""


# ---------------------------------------------------------------------------
# Policy models
# ---------------------------------------------------------------------------

class Policy(BaseModel):
    policy_id:   str
    category:    str
    title:       str
    summary:     str
    full_text:   str
    applies_to:  list[str]  = Field(default_factory=list)
    last_updated: str


# ---------------------------------------------------------------------------
# Support ticket models
# ---------------------------------------------------------------------------

class SupportTicket(BaseModel):
    ticket_id:      str
    customer_ref:   str
    order_id:       Optional[str] = None
    subject:        str
    body:           str
    created_at:     datetime
    channel:        str = "email"   # email | chat | phone_transcript


class ClassificationResult(BaseModel):
    ticket_id:     str
    intent:        TicketIntent
    confidence:    float = Field(ge=0.0, le=1.0)
    reasoning:     str
    risk_level:    RiskLevel
    needs_approval: bool
    escalation_reasons: list[str] = Field(default_factory=list)


class ValidationResult(BaseModel):
    ticket_id:         str
    order_facts_ok:    bool
    policy_compliant:  bool
    issues:            list[str] = Field(default_factory=list)
    recommendations:   list[str] = Field(default_factory=list)


class DraftResponse(BaseModel):
    ticket_id:    str
    draft:        str
    approved:     bool = False
    approver:     Optional[str] = None
    approved_at:  Optional[datetime] = None


class WorkflowOutcome(BaseModel):
    ticket_id:          str
    intent:             TicketIntent
    risk_level:         RiskLevel
    needs_approval:     bool
    approved:           Optional[bool] = None
    validation_passed:  bool
    escalation_reasons: list[str]
    response_sent:      bool
    latency_ms:         int
    error:              Optional[str] = None
    timestamp:          datetime
