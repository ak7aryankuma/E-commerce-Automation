"""
Mock order data — 20 synthetic orders covering every edge-case status.
No real customer names, addresses, or payment data.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

ORDERS: list[dict] = [
    # ── Standard delivered, refund eligible ──────────────────────────────
    {
        "order_id": "ORD-1001",
        "customer_ref": "CUST-AAA",
        "status": "delivered",
        "placed_date": "2026-09-20",
        "estimated_delivery": "2026-09-27",
        "actual_delivery": "2026-09-26",
        "shipping_carrier": "FedEx",
        "tracking_number": "7489234756",
        "items": [
            {"sku": "SKU-BLU-XL", "name": "Classic Blue Hoodie (XL)", "quantity": 1, "unit_price": 59.99, "returnable": True},
            {"sku": "SKU-CAP-BLK", "name": "Baseball Cap (Black)", "quantity": 2, "unit_price": 24.99, "returnable": True},
        ],
        "total_amount": 109.97,
        "currency": "USD",
        "refund_eligibility": "eligible",
        "refund_window_days": 30,
        "notes": "",
    },
    # ── Shipped, in transit ───────────────────────────────────────────────
    {
        "order_id": "ORD-1002",
        "customer_ref": "CUST-BBB",
        "status": "shipped",
        "placed_date": "2026-10-15",
        "estimated_delivery": "2026-10-23",
        "actual_delivery": None,
        "shipping_carrier": "UPS",
        "tracking_number": "1Z999AA10123456784",
        "items": [
            {"sku": "SKU-SNK-WHT-42", "name": "Running Sneakers (White, EU42)", "quantity": 1, "unit_price": 129.99, "returnable": True},
        ],
        "total_amount": 129.99,
        "currency": "USD",
        "refund_eligibility": "requires_review",
        "refund_window_days": 30,
        "notes": "Package left facility, no delivery exception.",
    },
    # ── Pending, just placed ──────────────────────────────────────────────
    {
        "order_id": "ORD-1003",
        "customer_ref": "CUST-CCC",
        "status": "pending",
        "placed_date": "2026-10-22",
        "estimated_delivery": "2026-10-30",
        "actual_delivery": None,
        "shipping_carrier": "USPS",
        "tracking_number": "9400111899223397920785",
        "items": [
            {"sku": "SKU-MUG-BLK", "name": "Ceramic Coffee Mug (Black)", "quantity": 3, "unit_price": 14.99, "returnable": True},
        ],
        "total_amount": 44.97,
        "currency": "USD",
        "refund_eligibility": "requires_review",
        "refund_window_days": 30,
        "notes": "Order pending payment confirmation.",
    },
    # ── Cancelled ─────────────────────────────────────────────────────────
    {
        "order_id": "ORD-1004",
        "customer_ref": "CUST-DDD",
        "status": "cancelled",
        "placed_date": "2026-10-01",
        "estimated_delivery": None,
        "actual_delivery": None,
        "shipping_carrier": "N/A",
        "tracking_number": "N/A",
        "items": [
            {"sku": "SKU-DESK-LAMP", "name": "LED Desk Lamp (White)", "quantity": 1, "unit_price": 39.99, "returnable": False},
        ],
        "total_amount": 39.99,
        "currency": "USD",
        "refund_eligibility": "eligible",
        "refund_window_days": 30,
        "notes": "Cancelled by customer within 1 hour of placement.",
    },
    # ── Already fully refunded ────────────────────────────────────────────
    {
        "order_id": "ORD-1005",
        "customer_ref": "CUST-EEE",
        "status": "refunded",
        "placed_date": "2026-09-01",
        "estimated_delivery": "2026-09-08",
        "actual_delivery": "2026-09-07",
        "shipping_carrier": "DHL",
        "tracking_number": "DHL-00340434683608404920",
        "items": [
            {"sku": "SKU-WATCH-SLV", "name": "Minimalist Watch (Silver)", "quantity": 1, "unit_price": 199.99, "returnable": False},
        ],
        "total_amount": 199.99,
        "currency": "USD",
        "refund_eligibility": "already_refunded",
        "refund_window_days": 30,
        "notes": "Full refund processed 2026-09-15. Case closed.",
    },
    # ── Delivered late, refund window expiring soon ───────────────────────
    {
        "order_id": "ORD-1006",
        "customer_ref": "CUST-FFF",
        "status": "delivered",
        "placed_date": "2026-09-18",
        "estimated_delivery": "2026-09-25",
        "actual_delivery": "2026-10-02",
        "shipping_carrier": "FedEx",
        "tracking_number": "7200291834756",
        "items": [
            {"sku": "SKU-JEANS-32", "name": "Slim Fit Jeans (W32/L30)", "quantity": 1, "unit_price": 79.99, "returnable": True},
        ],
        "total_amount": 79.99,
        "currency": "USD",
        "refund_eligibility": "eligible",
        "refund_window_days": 30,
        "notes": "Delivered 7 days late. Customer eligible for shipping refund per late-delivery policy.",
    },
    # ── Damaged item reported ─────────────────────────────────────────────
    {
        "order_id": "ORD-1007",
        "customer_ref": "CUST-GGG",
        "status": "delivered",
        "placed_date": "2026-10-05",
        "estimated_delivery": "2026-10-12",
        "actual_delivery": "2026-10-13",
        "shipping_carrier": "UPS",
        "tracking_number": "1Z999AA10987654321",
        "items": [
            {"sku": "SKU-FRAME-A3", "name": "Wooden Photo Frame (A3)", "quantity": 2, "unit_price": 34.99, "returnable": True},
        ],
        "total_amount": 69.98,
        "currency": "USD",
        "refund_eligibility": "eligible",
        "refund_window_days": 30,
        "notes": "Customer reported frame glass broken on arrival.",
    },
    # ── High-value order, partial refund already issued ───────────────────
    {
        "order_id": "ORD-1008",
        "customer_ref": "CUST-HHH",
        "status": "partially_refunded",
        "placed_date": "2026-09-10",
        "estimated_delivery": "2026-09-17",
        "actual_delivery": "2026-09-16",
        "shipping_carrier": "DHL",
        "tracking_number": "DHL-00340434683608404921",
        "items": [
            {"sku": "SKU-LAPTOP-BAG", "name": "Leather Laptop Bag (15in)", "quantity": 1, "unit_price": 249.99, "returnable": True},
            {"sku": "SKU-MOUSE-WL",   "name": "Wireless Mouse",             "quantity": 1, "unit_price": 49.99,  "returnable": True},
        ],
        "total_amount": 299.98,
        "currency": "USD",
        "refund_eligibility": "requires_review",
        "refund_window_days": 30,
        "notes": "Partial refund of $49.99 issued for mouse (wrong colour). Bag not yet returned.",
    },
    # ── Out-of-window return request ──────────────────────────────────────
    {
        "order_id": "ORD-1009",
        "customer_ref": "CUST-III",
        "status": "delivered",
        "placed_date": "2026-08-01",
        "estimated_delivery": "2026-08-08",
        "actual_delivery": "2026-08-07",
        "shipping_carrier": "USPS",
        "tracking_number": "9400111899223397920786",
        "items": [
            {"sku": "SKU-YOGA-MAT", "name": "Yoga Mat (Purple)", "quantity": 1, "unit_price": 44.99, "returnable": True},
        ],
        "total_amount": 44.99,
        "currency": "USD",
        "refund_eligibility": "ineligible",
        "refund_window_days": 30,
        "notes": "Delivered 2026-08-07. 30-day window expired 2026-09-06. Ineligible for standard refund.",
    },
    # ── Non-returnable item ───────────────────────────────────────────────
    {
        "order_id": "ORD-1010",
        "customer_ref": "CUST-JJJ",
        "status": "delivered",
        "placed_date": "2026-10-10",
        "estimated_delivery": "2026-10-17",
        "actual_delivery": "2026-10-16",
        "shipping_carrier": "FedEx",
        "tracking_number": "7200291834757",
        "items": [
            {"sku": "SKU-PERFUME-50", "name": "Eau de Parfum (50ml)",   "quantity": 1, "unit_price": 89.99, "returnable": False},
            {"sku": "SKU-LIP-RED",    "name": "Lipstick (Classic Red)", "quantity": 2, "unit_price": 19.99, "returnable": False},
        ],
        "total_amount": 129.97,
        "currency": "USD",
        "refund_eligibility": "ineligible",
        "refund_window_days": 0,
        "notes": "Beauty / personal care items are non-returnable for hygiene reasons.",
    },
    # ── Processing (not yet shipped) ──────────────────────────────────────
    {
        "order_id": "ORD-1011",
        "customer_ref": "CUST-KKK",
        "status": "processing",
        "placed_date": "2026-10-21",
        "estimated_delivery": "2026-10-28",
        "actual_delivery": None,
        "shipping_carrier": "UPS",
        "tracking_number": "AWAITING_PICKUP",
        "items": [
            {"sku": "SKU-BOOK-SET", "name": "Bestseller Book Set (x5)", "quantity": 1, "unit_price": 74.95, "returnable": True},
        ],
        "total_amount": 74.95,
        "currency": "USD",
        "refund_eligibility": "eligible",
        "refund_window_days": 30,
        "notes": "",
    },
    # ── Delivered but customer claims non-receipt ─────────────────────────
    {
        "order_id": "ORD-1012",
        "customer_ref": "CUST-LLL",
        "status": "delivered",
        "placed_date": "2026-10-08",
        "estimated_delivery": "2026-10-15",
        "actual_delivery": "2026-10-14",
        "shipping_carrier": "FedEx",
        "tracking_number": "7200291834758",
        "items": [
            {"sku": "SKU-HEADPHONES", "name": "Noise-Cancelling Headphones", "quantity": 1, "unit_price": 299.99, "returnable": True},
        ],
        "total_amount": 299.99,
        "currency": "USD",
        "refund_eligibility": "requires_review",
        "refund_window_days": 30,
        "notes": "Carrier shows delivered to mailbox. Customer disputes receipt. Requires investigation.",
    },
    # ── Wrong item shipped ────────────────────────────────────────────────
    {
        "order_id": "ORD-1013",
        "customer_ref": "CUST-MMM",
        "status": "delivered",
        "placed_date": "2026-10-12",
        "estimated_delivery": "2026-10-19",
        "actual_delivery": "2026-10-18",
        "shipping_carrier": "USPS",
        "tracking_number": "9400111899223397920787",
        "items": [
            {"sku": "SKU-TSHIRT-RED-M", "name": "Classic T-Shirt (Red, M)", "quantity": 2, "unit_price": 29.99, "returnable": True},
        ],
        "total_amount": 59.98,
        "currency": "USD",
        "refund_eligibility": "eligible",
        "refund_window_days": 30,
        "notes": "Customer ordered Red/M but received Blue/L. Wrong fulfilment confirmed.",
    },
    # ── International order, customs delay ───────────────────────────────
    {
        "order_id": "ORD-1014",
        "customer_ref": "CUST-NNN",
        "status": "shipped",
        "placed_date": "2026-10-01",
        "estimated_delivery": "2026-10-20",
        "actual_delivery": None,
        "shipping_carrier": "DHL",
        "tracking_number": "DHL-00340434683608404922",
        "items": [
            {"sku": "SKU-SCARF-WOOL", "name": "Cashmere Scarf (Beige)", "quantity": 1, "unit_price": 119.99, "returnable": True},
        ],
        "total_amount": 119.99,
        "currency": "USD",
        "refund_eligibility": "requires_review",
        "refund_window_days": 30,
        "notes": "Held in customs since 2026-10-17. International shipping SLA 15 business days.",
    },
    # ── Gift order, customer wants to return without receipt ──────────────
    {
        "order_id": "ORD-1015",
        "customer_ref": "CUST-OOO",
        "status": "delivered",
        "placed_date": "2026-10-03",
        "estimated_delivery": "2026-10-10",
        "actual_delivery": "2026-10-09",
        "shipping_carrier": "UPS",
        "tracking_number": "1Z999AA10987654322",
        "items": [
            {"sku": "SKU-GIFT-SET", "name": "Luxury Gift Set", "quantity": 1, "unit_price": 149.99, "returnable": True},
        ],
        "total_amount": 149.99,
        "currency": "USD",
        "refund_eligibility": "requires_review",
        "refund_window_days": 30,
        "notes": "Marked as gift. Recipient (not purchaser) requesting return. Policy exception may apply.",
    },
    # ── Subscription box, auto-renewed ───────────────────────────────────
    {
        "order_id": "ORD-1016",
        "customer_ref": "CUST-PPP",
        "status": "shipped",
        "placed_date": "2026-10-01",
        "estimated_delivery": "2026-10-07",
        "actual_delivery": None,
        "shipping_carrier": "USPS",
        "tracking_number": "9400111899223397920788",
        "items": [
            {"sku": "SKU-SUB-OCT", "name": "Monthly Subscription Box (Oct)", "quantity": 1, "unit_price": 34.99, "returnable": False},
        ],
        "total_amount": 34.99,
        "currency": "USD",
        "refund_eligibility": "requires_review",
        "refund_window_days": 7,
        "notes": "Auto-renewed subscription. Customer claims they cancelled prior to renewal.",
    },
    # ── Duplicate order placed by mistake ─────────────────────────────────
    {
        "order_id": "ORD-1017",
        "customer_ref": "CUST-QQQ",
        "status": "processing",
        "placed_date": "2026-10-22",
        "estimated_delivery": "2026-10-29",
        "actual_delivery": None,
        "shipping_carrier": "FedEx",
        "tracking_number": "AWAITING_PICKUP",
        "items": [
            {"sku": "SKU-SNEAKER-BLK-41", "name": "Running Sneakers (Black, EU41)", "quantity": 1, "unit_price": 129.99, "returnable": True},
        ],
        "total_amount": 129.99,
        "currency": "USD",
        "refund_eligibility": "eligible",
        "refund_window_days": 30,
        "notes": "Duplicate of ORD-1002 (different size). Customer requests cancellation.",
    },
    # ── VIP / high-value customer with complaint ──────────────────────────
    {
        "order_id": "ORD-1018",
        "customer_ref": "CUST-RRR",
        "status": "delivered",
        "placed_date": "2026-09-25",
        "estimated_delivery": "2026-09-29",
        "actual_delivery": "2026-10-04",
        "shipping_carrier": "DHL",
        "tracking_number": "DHL-00340434683608404923",
        "items": [
            {"sku": "SKU-SOFA-GRY", "name": "2-Seater Sofa (Grey)", "quantity": 1, "unit_price": 799.00, "returnable": True},
            {"sku": "SKU-CUSHION-SET", "name": "Cushion Set (x4)", "quantity": 1, "unit_price": 79.99, "returnable": True},
        ],
        "total_amount": 878.99,
        "currency": "USD",
        "refund_eligibility": "requires_review",
        "refund_window_days": 14,
        "notes": "Delivered 5 days late. Customer is a VIP (5+ orders). Expedited handling required.",
    },
    # ── Processing, customer wants to change delivery address ─────────────
    {
        "order_id": "ORD-1019",
        "customer_ref": "CUST-SSS",
        "status": "processing",
        "placed_date": "2026-10-22",
        "estimated_delivery": "2026-10-27",
        "actual_delivery": None,
        "shipping_carrier": "UPS",
        "tracking_number": "AWAITING_PICKUP",
        "items": [
            {"sku": "SKU-PLANNER-2027", "name": "2027 Daily Planner", "quantity": 1, "unit_price": 22.99, "returnable": True},
        ],
        "total_amount": 22.99,
        "currency": "USD",
        "refund_eligibility": "eligible",
        "refund_window_days": 30,
        "notes": "Address change possible while status is 'processing'.",
    },
    # ── Allergen / health-safety complaint ───────────────────────────────
    {
        "order_id": "ORD-1020",
        "customer_ref": "CUST-TTT",
        "status": "delivered",
        "placed_date": "2026-10-08",
        "estimated_delivery": "2026-10-15",
        "actual_delivery": "2026-10-14",
        "shipping_carrier": "FedEx",
        "tracking_number": "7200291834759",
        "items": [
            {"sku": "SKU-LOTION-ROSE", "name": "Rose Hand Lotion (200ml)", "quantity": 2, "unit_price": 18.99, "returnable": False},
        ],
        "total_amount": 37.98,
        "currency": "USD",
        "refund_eligibility": "eligible",
        "refund_window_days": 30,
        "notes": "Customer reports allergic reaction. Requires escalation per product safety policy.",
    },
]


def get_orders_dict() -> dict[str, dict]:
    """Return orders indexed by order_id for O(1) lookup."""
    return {o["order_id"]: o for o in ORDERS}


def save_orders_json(path: str = "api/data/orders.json") -> None:
    """Persist orders to JSON (used at startup for easy inspection)."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(ORDERS, f, indent=2, default=str)
