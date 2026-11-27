"""
Automated tests for the FastAPI support service.
Run: pytest tests/ -v
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

# The test must run from the project root so imports resolve correctly
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from api.main import app

client = TestClient(app)


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------
class TestHealth:
    def test_root(self):
        r = client.get("/")
        assert r.status_code == 200
        assert r.json()["status"] == "healthy"

    def test_health(self):
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------
class TestOrders:
    def test_list_orders(self):
        r = client.get("/orders/")
        assert r.status_code == 200
        data = r.json()
        assert data["count"] == 20
        assert "ORD-1001" in data["order_ids"]

    def test_get_known_order(self):
        r = client.get("/orders/ORD-1001")
        assert r.status_code == 200
        order = r.json()
        assert order["order_id"] == "ORD-1001"
        assert order["status"] == "delivered"
        assert order["refund_eligibility"] == "eligible"

    def test_get_order_case_insensitive(self):
        r = client.get("/orders/ord-1001")
        assert r.status_code == 200

    def test_get_unknown_order_404(self):
        r = client.get("/orders/ORD-9999")
        assert r.status_code == 404

    def test_refund_eligibility_eligible(self):
        r = client.get("/orders/ORD-1001/refund-eligibility")
        assert r.status_code == 200
        assert r.json()["refund_eligibility"] == "eligible"

    def test_refund_eligibility_ineligible(self):
        r = client.get("/orders/ORD-1009/refund-eligibility")
        assert r.status_code == 200
        assert r.json()["refund_eligibility"] == "ineligible"

    def test_refund_eligibility_already_refunded(self):
        r = client.get("/orders/ORD-1005/refund-eligibility")
        assert r.status_code == 200
        assert r.json()["refund_eligibility"] == "already_refunded"

    def test_refund_eligibility_unknown_order_404(self):
        r = client.get("/orders/ORD-9999/refund-eligibility")
        assert r.status_code == 404

    def test_order_has_items(self):
        r = client.get("/orders/ORD-1001")
        items = r.json()["items"]
        assert len(items) >= 1
        assert "sku" in items[0]
        assert "unit_price" in items[0]

    def test_shipped_order_no_actual_delivery(self):
        r = client.get("/orders/ORD-1002")
        assert r.status_code == 200
        assert r.json()["actual_delivery"] is None

    def test_cancelled_order(self):
        r = client.get("/orders/ORD-1004")
        assert r.json()["status"] == "cancelled"


# ---------------------------------------------------------------------------
# Policies
# ---------------------------------------------------------------------------
class TestPolicies:
    def test_list_all_policies(self):
        r = client.get("/policies/")
        assert r.status_code == 200
        data = r.json()
        assert data["count"] == 12

    def test_filter_by_category(self):
        r = client.get("/policies/?category=returns")
        assert r.status_code == 200
        data = r.json()
        assert all(p["category"] == "returns" for p in data["policies"])
        assert data["count"] >= 1

    def test_filter_by_intent(self):
        r = client.get("/policies/?intent=refund_request")
        data = r.json()
        assert data["count"] >= 1
        for p in data["policies"]:
            assert "refund_request" in p["applies_to"]

    def test_get_known_policy(self):
        r = client.get("/policies/P-001")
        assert r.status_code == 200
        assert r.json()["policy_id"] == "P-001"
        assert "returns" in r.json()["category"]

    def test_get_policy_case_insensitive(self):
        r = client.get("/policies/p-001")
        assert r.status_code == 200

    def test_get_unknown_policy_404(self):
        r = client.get("/policies/P-999")
        assert r.status_code == 404

    def test_policies_for_intent(self):
        r = client.get("/policies/intent/damaged_item")
        assert r.status_code == 200
        data = r.json()
        assert data["count"] >= 1
        assert data["intent"] == "damaged_item"

    def test_safety_policy_exists(self):
        r = client.get("/policies/P-012")
        assert r.status_code == 200
        assert r.json()["category"] == "safety"


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
class TestValidation:
    BASE = "/validate/"

    def _post(self, payload: dict):
        return client.post(self.BASE, json=payload)

    def test_valid_refund_eligible_order(self):
        r = self._post({
            "ticket_id": "TKT-TEST-001",
            "order_id": "ORD-1001",
            "intent": "refund_request",
        })
        assert r.status_code == 200
        data = r.json()
        assert data["order_facts_ok"] is True
        assert "HIGH_RISK_INTENT" in data["risk_flags"]

    def test_ineligible_refund_flagged(self):
        r = self._post({
            "ticket_id": "TKT-TEST-002",
            "order_id": "ORD-1009",
            "intent": "refund_request",
        })
        data = r.json()
        assert data["policy_compliant"] is False
        assert "REFUND_INELIGIBLE" in data["risk_flags"]

    def test_already_refunded_flagged(self):
        r = self._post({
            "ticket_id": "TKT-TEST-003",
            "order_id": "ORD-1005",
            "intent": "refund_request",
        })
        data = r.json()
        assert data["policy_compliant"] is False
        assert "ALREADY_REFUNDED" in data["risk_flags"]

    def test_missing_order_id(self):
        r = self._post({
            "ticket_id": "TKT-TEST-004",
            "order_id": None,
            "intent": "refund_request",
        })
        data = r.json()
        assert data["order_facts_ok"] is False
        assert "MISSING_ORDER_ID" in data["risk_flags"]

    def test_unknown_order_id(self):
        r = self._post({
            "ticket_id": "TKT-TEST-005",
            "order_id": "ORD-9999",
            "intent": "delivery_inquiry",
        })
        data = r.json()
        assert data["order_facts_ok"] is False
        assert "UNKNOWN_ORDER_ID" in data["risk_flags"]

    def test_status_mismatch_flagged(self):
        r = self._post({
            "ticket_id": "TKT-TEST-006",
            "order_id": "ORD-1001",
            "intent": "delivery_inquiry",
            "claimed_status": "shipped",   # actual: delivered
        })
        data = r.json()
        assert data["order_facts_ok"] is False
        assert "STATUS_MISMATCH" in data["risk_flags"]

    def test_amount_exceeds_order_total(self):
        r = self._post({
            "ticket_id": "TKT-TEST-007",
            "order_id": "ORD-1001",    # total $109.97
            "intent": "refund_request",
            "claimed_amount": 500.00,
        })
        data = r.json()
        assert data["order_facts_ok"] is False
        assert "AMOUNT_EXCEEDS_ORDER_TOTAL" in data["risk_flags"]

    def test_cancellation_of_shipped_order(self):
        r = self._post({
            "ticket_id": "TKT-TEST-008",
            "order_id": "ORD-1002",   # status: shipped
            "intent": "order_cancellation",
        })
        data = r.json()
        assert data["policy_compliant"] is False
        assert "CANCELLATION_NOT_POSSIBLE" in data["risk_flags"]

    def test_complaint_escalation_high_risk(self):
        r = self._post({
            "ticket_id": "TKT-TEST-009",
            "order_id": "ORD-1018",
            "intent": "complaint_escalation",
        })
        data = r.json()
        assert "HIGH_RISK_INTENT" in data["risk_flags"]

    def test_delivery_inquiry_delivered_order_recommendation(self):
        r = self._post({
            "ticket_id": "TKT-TEST-010",
            "order_id": "ORD-1001",
            "intent": "delivery_inquiry",
        })
        data = r.json()
        assert data["order_facts_ok"] is True
        # Should recommend checking with carrier
        assert any("delivered" in rec.lower() or "carrier" in rec.lower()
                   for rec in data["recommendations"])

    def test_all_checks_pass_low_risk(self):
        r = self._post({
            "ticket_id": "TKT-TEST-011",
            "order_id": "ORD-1001",
            "intent": "delivery_inquiry",
        })
        data = r.json()
        assert data["order_facts_ok"] is True
        assert r.status_code == 200
