"""
Support policies for the mock Shopify-style store.
Covers delivery, returns, refunds, damaged items, and complaints.
"""
from __future__ import annotations

POLICIES: list[dict] = [
    # ------------------------------------------------------------------
    # P-001 Standard Return Policy
    # ------------------------------------------------------------------
    {
        "policy_id": "P-001",
        "category": "returns",
        "title": "Standard Return Policy",
        "summary": "Most items can be returned within 30 days of delivery for a full refund.",
        "full_text": (
            "Customers may return most unused, undamaged items in original packaging within 30 days "
            "of the delivery date. To initiate a return, contact support with your order ID. A prepaid "
            "return label will be emailed within 24 hours. Refunds are processed within 5–7 business "
            "days of the warehouse receiving the returned item. Items must be unused and in original "
            "condition; opened consumables, personalised items, and digital downloads are excluded."
        ),
        "applies_to": ["return_request", "refund_request"],
        "last_updated": "2026-01-15",
    },
    # ------------------------------------------------------------------
    # P-002 Non-Returnable Items
    # ------------------------------------------------------------------
    {
        "policy_id": "P-002",
        "category": "returns",
        "title": "Non-Returnable Items",
        "summary": "Certain categories cannot be returned for hygiene or safety reasons.",
        "full_text": (
            "The following categories are non-returnable: (1) Beauty and personal care products once "
            "opened or used. (2) Perishable food and consumable items. (3) Personalised or custom-made "
            "products. (4) Digital downloads and software licences. (5) Hazardous materials. "
            "If a non-returnable item arrives damaged or defective, contact support within 48 hours "
            "of delivery for an exception review. Health or safety complaints are treated with priority "
            "and escalated regardless of return eligibility."
        ),
        "applies_to": ["return_request", "refund_request", "damaged_item", "complaint"],
        "last_updated": "2026-01-15",
    },
    # ------------------------------------------------------------------
    # P-003 Refund Processing
    # ------------------------------------------------------------------
    {
        "policy_id": "P-003",
        "category": "refunds",
        "title": "Refund Processing Policy",
        "summary": "Refunds are returned to the original payment method within 5–7 business days.",
        "full_text": (
            "Once a return is received and inspected, refunds are issued to the original payment method "
            "within 5–7 business days. Original shipping fees are non-refundable unless the return is "
            "due to our error (wrong item, damaged in transit). For cancelled orders that have not yet "
            "shipped, refunds are processed within 1–2 business days. Partial refunds may be issued "
            "where only part of an order is returned or where items show signs of use. A refund may "
            "not be processed without a completed return unless a waiver is approved by a supervisor."
        ),
        "applies_to": ["refund_request", "order_cancellation"],
        "last_updated": "2026-03-01",
    },
    # ------------------------------------------------------------------
    # P-004 Damaged or Defective Items
    # ------------------------------------------------------------------
    {
        "policy_id": "P-004",
        "category": "damaged_items",
        "title": "Damaged or Defective Item Policy",
        "summary": "Report damage within 48 hours of delivery for a free replacement or full refund.",
        "full_text": (
            "If an item arrives damaged or defective, customers must contact support within 48 hours "
            "of delivery. Photographic evidence of the damage must be provided. Upon verification, "
            "the customer may choose either a free replacement (subject to stock availability) or a "
            "full refund including original shipping. Return shipping for damaged items is always "
            "prepaid by us. Health or safety incidents (e.g. allergic reactions, product failure "
            "causing injury) must be escalated to the Safety team immediately; a supervisor must "
            "approve the resolution."
        ),
        "applies_to": ["damaged_item", "complaint_escalation"],
        "last_updated": "2026-02-10",
    },
    # ------------------------------------------------------------------
    # P-005 Late Delivery Compensation
    # ------------------------------------------------------------------
    {
        "policy_id": "P-005",
        "category": "delivery",
        "title": "Late Delivery Compensation Policy",
        "summary": "Orders arriving more than 3 days past estimated delivery qualify for shipping fee refund.",
        "full_text": (
            "If an order is delivered more than 3 business days after the estimated delivery date, "
            "the customer is entitled to a refund of the shipping fee paid. For delays exceeding "
            "7 business days, a 10% merchandise discount voucher is also issued. Delays caused by "
            "customs holds on international orders, force majeure events, or incorrect addresses "
            "provided by the customer do not qualify. To claim compensation, contact support with "
            "the order ID; no return is required."
        ),
        "applies_to": ["delivery_inquiry", "complaint"],
        "last_updated": "2026-04-05",
    },
    # ------------------------------------------------------------------
    # P-006 Order Cancellation
    # ------------------------------------------------------------------
    {
        "policy_id": "P-006",
        "category": "cancellation",
        "title": "Order Cancellation Policy",
        "summary": "Orders can be cancelled free of charge before they are shipped.",
        "full_text": (
            "Customers may cancel an order at no cost while its status is 'pending' or 'processing'. "
            "Once an order has shipped (status: 'shipped'), cancellation is no longer possible; the "
            "customer must wait for delivery and then initiate a standard return. For same-day "
            "cancellations of high-value orders (over $500), an agent must confirm the request. "
            "Refunds for cancelled orders are processed within 1–2 business days."
        ),
        "applies_to": ["order_cancellation"],
        "last_updated": "2026-01-15",
    },
    # ------------------------------------------------------------------
    # P-007 Subscription Auto-Renewal
    # ------------------------------------------------------------------
    {
        "policy_id": "P-007",
        "category": "subscriptions",
        "title": "Subscription Auto-Renewal Policy",
        "summary": "Subscriptions auto-renew unless cancelled at least 24 hours before the renewal date.",
        "full_text": (
            "Monthly subscriptions renew automatically on the billing date. Customers must cancel "
            "at least 24 hours before the next renewal to avoid being charged. Cancellation requests "
            "received after billing but within 7 days of the renewal date are reviewed on a case-by-case "
            "basis; a refund may be granted at agent discretion if the subscription box has not yet "
            "shipped. Once shipped, subscription boxes are non-returnable."
        ),
        "applies_to": ["refund_request", "order_cancellation"],
        "last_updated": "2026-05-20",
    },
    # ------------------------------------------------------------------
    # P-008 Wrong Item Shipped
    # ------------------------------------------------------------------
    {
        "policy_id": "P-008",
        "category": "fulfilment_errors",
        "title": "Wrong Item Fulfilment Policy",
        "summary": "If we ship the wrong item, we send the correct one and cover return shipping.",
        "full_text": (
            "If a customer receives an item different from what was ordered (wrong SKU, size, colour, "
            "or model), they should contact support within 7 days of delivery. Upon confirmation (photo "
            "evidence or SKU check), we will: (1) ship the correct item at no additional cost with "
            "expedited shipping; or (2) issue a full refund if the correct item is out of stock. "
            "A prepaid return label for the wrong item will be provided. No penalty is applied to "
            "the customer's account."
        ),
        "applies_to": ["return_request", "refund_request", "complaint"],
        "last_updated": "2026-03-15",
    },
    # ------------------------------------------------------------------
    # P-009 International Orders & Customs
    # ------------------------------------------------------------------
    {
        "policy_id": "P-009",
        "category": "delivery",
        "title": "International Orders & Customs Policy",
        "summary": "International delivery SLA is 10–15 business days; customs delays may extend this.",
        "full_text": (
            "International orders are shipped via DHL or equivalent and typically arrive within "
            "10–15 business days. Customers are responsible for any import duties, taxes, or customs "
            "fees levied by their country. Customs holds may delay delivery beyond the estimated date; "
            "such delays do not qualify for late-delivery compensation. Refused or uncollected customs "
            "shipments returned to us incur a 20% restocking fee. If an international order exceeds "
            "30 business days in transit without delivery, contact support to open an investigation."
        ),
        "applies_to": ["delivery_inquiry"],
        "last_updated": "2026-02-28",
    },
    # ------------------------------------------------------------------
    # P-010 Gift Returns
    # ------------------------------------------------------------------
    {
        "policy_id": "P-010",
        "category": "returns",
        "title": "Gift Return Policy",
        "summary": "Gift recipients can return eligible items for store credit without contacting the purchaser.",
        "full_text": (
            "Gift recipients may return eligible items within 30 days of the original delivery date "
            "for store credit (not a cash refund). The gift recipient must contact support with the "
            "order ID (found on the packing slip) or the purchaser's email address. Store credit is "
            "issued within 2 business days of the return being received. The original purchaser is "
            "not notified of the return. Cash refunds for gifts require purchaser authorisation."
        ),
        "applies_to": ["return_request"],
        "last_updated": "2026-01-15",
    },
    # ------------------------------------------------------------------
    # P-011 Policy Exceptions & Supervisor Approval
    # ------------------------------------------------------------------
    {
        "policy_id": "P-011",
        "category": "exceptions",
        "title": "Policy Exception & Supervisor Approval",
        "summary": "Exceptions to standard policies require documented supervisor approval.",
        "full_text": (
            "Any deviation from published policies — including out-of-window refunds, waivers on "
            "non-returnable items, or compensation beyond standard entitlements — must be approved "
            "by a supervisor. The approving supervisor must log their name, employee ID, and reasoning "
            "in the ticket before any action is taken. Agents may not grant policy exceptions "
            "unilaterally. Repeated exception requests from the same customer should be flagged for "
            "fraud review."
        ),
        "applies_to": ["policy_exception", "refund_request", "complaint_escalation"],
        "last_updated": "2026-06-01",
    },
    # ------------------------------------------------------------------
    # P-012 Health & Safety Incidents
    # ------------------------------------------------------------------
    {
        "policy_id": "P-012",
        "category": "safety",
        "title": "Health & Safety Incident Policy",
        "summary": "Reports of injury, allergic reaction, or product safety issues are treated as critical.",
        "full_text": (
            "Any ticket reporting physical harm, allergic reactions, or product safety concerns is "
            "classified as CRITICAL and must be escalated to the Safety team within 1 hour. A full "
            "refund (including shipping) must be offered immediately regardless of return eligibility "
            "or refund window. The product lot number and batch code must be recorded. A Safety team "
            "supervisor must review and approve all resolutions. Legal and compliance teams must be "
            "notified if the incident may involve regulatory reporting obligations."
        ),
        "applies_to": ["complaint_escalation", "damaged_item"],
        "last_updated": "2026-07-10",
    },
]


def get_policies_dict() -> dict[str, dict]:
    """Return policies indexed by policy_id."""
    return {p["policy_id"]: p for p in POLICIES}


def get_policies_by_intent(intent: str) -> list[dict]:
    """Return all policies applicable to a given intent string."""
    return [p for p in POLICIES if intent in p.get("applies_to", [])]
