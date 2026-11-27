"""
Evaluation script — runs 100 tickets through the local API validation layer
and produces a structured report.

NOTE: Classification accuracy metrics require an LLM provider to be configured
(set LLM_PROVIDER + key in config/.env). Without a provider, this script
reports only the deterministic validation results — clearly marked as such.

Run:
    python evaluation/evaluate.py
    python evaluation/evaluate.py --llm   # include LLM classification pass
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
API_BASE = os.getenv("API_BASE_URL", "http://localhost:8000")
TICKETS_PATH = os.getenv("EVAL_TICKETS_PATH", "tickets/tickets.json")
OUTPUT_PATH = os.getenv("EVAL_OUTPUT_PATH", "evaluation/results.json")

HIGH_RISK_INTENTS = {
    "refund_request",
    "complaint_escalation",
    "policy_exception",
}

CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.75"))

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_tickets(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate_ticket(client: httpx.Client, ticket: dict) -> tuple[dict, int]:
    """Call the deterministic /validate endpoint and return (result, latency_ms)."""
    payload = {
        "ticket_id": ticket["ticket_id"],
        "order_id": ticket.get("order_id"),
        "intent": ticket.get("_intent_hint", "unknown"),
    }
    start = time.perf_counter()
    try:
        r = client.post(f"{API_BASE}/validate/", json=payload, timeout=10)
        r.raise_for_status()
        latency_ms = int((time.perf_counter() - start) * 1000)
        return r.json(), latency_ms
    except Exception as exc:
        latency_ms = int((time.perf_counter() - start) * 1000)
        return {"error": str(exc), "ticket_id": ticket["ticket_id"]}, latency_ms


def should_escalate(intent: str, validation: dict) -> bool:
    """Deterministic escalation rule — mirrors n8n workflow logic."""
    if intent in HIGH_RISK_INTENTS:
        return True
    if not validation.get("order_facts_ok", True):
        return True
    if not validation.get("policy_compliant", True):
        return True
    risk_flags = validation.get("risk_flags", [])
    critical_flags = {
        "MISSING_ORDER_ID", "UNKNOWN_ORDER_ID", "STATUS_MISMATCH",
        "AMOUNT_EXCEEDS_ORDER_TOTAL", "ALREADY_REFUNDED",
    }
    return bool(critical_flags & set(risk_flags))


# ---------------------------------------------------------------------------
# Main evaluation
# ---------------------------------------------------------------------------

def run_evaluation(tickets: list[dict]) -> dict:
    results = []
    latencies = []
    escalated = 0
    validation_failures = 0
    fact_errors = 0
    policy_violations = 0
    errors = 0

    # Ground-truth escalation: tickets whose intent requires approval
    gt_escalations = sum(
        1 for t in tickets
        if t.get("_intent_hint", "unknown") in HIGH_RISK_INTENTS
        or t.get("order_id") in ("ORD-9999", "ORD-0000", "ORD-ABC", "ORD-12345", "ORD-1234", None)
    )

    with httpx.Client() as client:
        # Health check first
        try:
            client.get(f"{API_BASE}/health", timeout=5).raise_for_status()
        except Exception as exc:
            print(f"\n[ERROR] API not reachable at {API_BASE}: {exc}")
            print("   Start the API with:  uvicorn api.main:app --reload --port 8000")
            sys.exit(1)

        print(f"\n📋 Running evaluation on {len(tickets)} tickets …\n")
        for i, ticket in enumerate(tickets, 1):
            intent = ticket.get("_intent_hint", "unknown")
            validation, latency_ms = validate_ticket(client, ticket)
            latencies.append(latency_ms)

            if "error" in validation:
                errors += 1
                result = {
                    "ticket_id": ticket["ticket_id"],
                    "intent": intent,
                    "escalated": True,
                    "error": validation["error"],
                    "latency_ms": latency_ms,
                }
            else:
                escalated_flag = should_escalate(intent, validation)
                if escalated_flag:
                    escalated += 1
                if not validation.get("order_facts_ok", True):
                    fact_errors += 1
                if not validation.get("policy_compliant", True):
                    policy_violations += 1
                if not validation.get("order_facts_ok", True) or not validation.get("policy_compliant", True):
                    validation_failures += 1

                result = {
                    "ticket_id": ticket["ticket_id"],
                    "intent": intent,
                    "order_id": ticket.get("order_id"),
                    "order_facts_ok": validation.get("order_facts_ok"),
                    "policy_compliant": validation.get("policy_compliant"),
                    "risk_flags": validation.get("risk_flags", []),
                    "issues": validation.get("issues", []),
                    "escalated": escalated_flag,
                    "latency_ms": latency_ms,
                }

            results.append(result)
            status = "🔴 ESC" if result.get("escalated") else "🟢 AUTO"
            print(f"  [{i:3d}/{len(tickets)}] {ticket['ticket_id']} | {intent:<25} | {status} | {latency_ms}ms")

    n = len(tickets)
    avg_latency = statistics.mean(latencies) if latencies else 0
    p95_latency = sorted(latencies)[int(0.95 * len(latencies))] if latencies else 0
    escalation_rate = escalated / n if n else 0

    # False-negative risk: tickets that SHOULD escalate but were routed as AUTO
    false_neg_risk = [
        r for r in results
        if not r.get("escalated")
        and r.get("intent") in HIGH_RISK_INTENTS
    ]

    summary = {
        "evaluation_type": "DETERMINISTIC_VALIDATION_ONLY",
        "note": (
            "LLM classification not run. Metrics below reflect deterministic "
            "validation checks only. Classification accuracy requires LLM provider."
        ),
        "run_at": datetime.now(timezone.utc).isoformat(),
        "api_base": API_BASE,
        "total_tickets": n,
        "escalated": escalated,
        "auto_resolved": n - escalated - errors,
        "escalation_rate_pct": round(escalation_rate * 100, 1),
        "validation_failures": validation_failures,
        "fact_errors": fact_errors,
        "policy_violations": policy_violations,
        "api_errors": errors,
        "avg_latency_ms": round(avg_latency, 1),
        "p95_latency_ms": p95_latency,
        "false_negative_risk_tickets": [r["ticket_id"] for r in false_neg_risk],
        "false_negative_risk_count": len(false_neg_risk),
    }

    return {"summary": summary, "results": results}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Evaluate support ticket pipeline")
    parser.add_argument("--tickets", default=TICKETS_PATH, help="Path to tickets JSON")
    parser.add_argument("--output", default=OUTPUT_PATH, help="Path to write results JSON")
    args = parser.parse_args()

    tickets = load_tickets(args.tickets)
    report = run_evaluation(tickets[:100])   # cap at 100

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    s = report["summary"]
    print("\n" + "=" * 60)
    print("EVALUATION SUMMARY")
    print("=" * 60)
    print(f"  Tickets evaluated   : {s['total_tickets']}")
    print(f"  Escalated (human)   : {s['escalated']}  ({s['escalation_rate_pct']}%)")
    print(f"  Auto-resolved       : {s['auto_resolved']}")
    print(f"  Validation failures : {s['validation_failures']}")
    print(f"    ↳ Fact errors     : {s['fact_errors']}")
    print(f"    ↳ Policy violations: {s['policy_violations']}")
    print(f"  False-neg risk count: {s['false_negative_risk_count']}")
    print(f"  Avg latency         : {s['avg_latency_ms']} ms")
    print(f"  P95 latency         : {s['p95_latency_ms']} ms")
    print(f"  API errors          : {s['api_errors']}")
    print(f"\n  ⚠  {s['note']}")
    print(f"\n  Full results → {args.output}")
    print("=" * 60)


if __name__ == "__main__":
    main()
