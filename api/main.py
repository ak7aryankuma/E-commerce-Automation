"""
FastAPI main application entry point.
"""
from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from datetime import datetime, timezone
from openpyxl import load_workbook

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.data.orders import save_orders_json
from api.routers import orders, policies, validation

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger("support-api")


# ---------------------------------------------------------------------------
# Lifespan (startup / shutdown)
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting E-commerce Support API …")
    # Persist orders JSON for easy inspection / external tooling
    save_orders_json("api/data/orders.json")
    logger.info("Mock order data written to api/data/orders.json")
    yield
    logger.info("Support API shutting down.")


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(
    title="E-commerce Customer Support API",
    description=(
        "Mock Shopify-style API providing order data, support policies, "
        "and deterministic ticket validation for the n8n workflow."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       # Restrict in production
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(orders.router)
app.include_router(policies.router)
app.include_router(validation.router)


# ---------------------------------------------------------------------------
# Middleware — request latency logging
# ---------------------------------------------------------------------------
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = int((time.perf_counter() - start) * 1000)
    logger.info(
        "method=%s path=%s status=%d latency_ms=%d",
        request.method, request.url.path, response.status_code, elapsed_ms,
    )
    return response


# ---------------------------------------------------------------------------
# Root / health
# ---------------------------------------------------------------------------
@app.get("/", include_in_schema=False)
def root():
    return {"service": "E-commerce Support API", "status": "healthy", "version": "1.0.0"}


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Excel Review Queue Endpoint
# ---------------------------------------------------------------------------
from fastapi import HTTPException
from pydantic import BaseModel
from typing import Optional, Any

REVIEW_QUEUE_PATH = Path(
    r"E:\N8N\review-queue\human_review_queue.xlsx"
)

class ReviewQueueRecord(BaseModel):
    ticket_id: str
    order_id: Optional[str] = None
    customer_message: str = ""
    intent: str = "other"
    confidence: Optional[float] = None
    risk_flags: Any = None
    validation_issues: Any = None
    recommendations: Any = None
    review_status: str = "pending_human_approval"

@app.post("/review-queue/")
def add_review_record(record: ReviewQueueRecord):
    if not REVIEW_QUEUE_PATH.exists():
        raise HTTPException(
            status_code=500,
            detail=f"Review workbook not found: {REVIEW_QUEUE_PATH}"
        )

    try:
        workbook = load_workbook(REVIEW_QUEUE_PATH)
        sheet = workbook.active

        created_at = datetime.now(timezone.utc).isoformat()

        sheet.append([
            record.ticket_id,
            record.order_id or "",
            record.customer_message,
            record.intent,
            record.confidence if record.confidence is not None else "",
            str(record.risk_flags or ""),
            str(record.validation_issues or ""),
            str(record.recommendations or ""),
            record.review_status,
            created_at,
        ])

        workbook.save(REVIEW_QUEUE_PATH)
        workbook.close()

        return {
            "success": True,
            "ticket_id": record.ticket_id,
            "review_status": record.review_status,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not write review record: {exc}"
        )


@app.get("/review-queue/pending")
def get_pending_reviews():
    if not REVIEW_QUEUE_PATH.exists():
        raise HTTPException(
            status_code=500,
            detail=f"Review workbook not found: {REVIEW_QUEUE_PATH}"
        )

    try:
        workbook = load_workbook(REVIEW_QUEUE_PATH, read_only=True)
        sheet = workbook.active

        rows = list(sheet.iter_rows(values_only=True))
        workbook.close()

        if not rows:
            return {"count": 0, "tickets": []}

        headers = [str(header) for header in rows[0]]
        tickets = []

        for row in rows[1:]:
            record = dict(zip(headers, row))

            if record.get("review_status") == "pending_human_approval":
                tickets.append(record)

        return {
            "count": len(tickets),
            "tickets": tickets
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not read review queue: {exc}"
        )


from typing import Literal

class ReviewDecision(BaseModel):
    decision: Literal["approve", "reject"]
    reviewer_notes: str = ""

@app.post("/review-queue/{ticket_id}/decision")
def decide_review(ticket_id: str, decision: ReviewDecision):
    if not REVIEW_QUEUE_PATH.exists():
        raise HTTPException(
            status_code=500,
            detail=f"Review workbook not found: {REVIEW_QUEUE_PATH}"
        )

    workbook = load_workbook(REVIEW_QUEUE_PATH)
    sheet = workbook.active

    try:
        headers = [
            cell.value for cell in sheet[1]
        ]
        if "ticket_id" not in headers or "review_status" not in headers:
            raise HTTPException(
                status_code=500,
                detail="Required Excel columns are missing."
            )

        ticket_col = headers.index("ticket_id") + 1
        status_col = headers.index("review_status") + 1

        notes_col = (
            headers.index("reviewer_notes") + 1
            if "reviewer_notes" in headers
            else None
        )

        found_row = None
        for row_num in range(2, sheet.max_row + 1):
            if sheet.cell(row_num, ticket_col).value == ticket_id:
                found_row = row_num
                break

        if found_row is None:
            raise HTTPException(
                status_code=404,
                detail=f"Ticket not found: {ticket_id}"
            )

        current_status = sheet.cell(found_row, status_col).value
        if current_status != "pending_human_approval":
            raise HTTPException(
                status_code=409,
                detail=f"Ticket is not pending review: {current_status}"
            )

        new_status = (
            "approved"
            if decision.decision == "approve"
            else "rejected"
        )

        sheet.cell(found_row, status_col).value = new_status

        if notes_col:
            sheet.cell(found_row, notes_col).value = decision.reviewer_notes

        workbook.save(REVIEW_QUEUE_PATH)

        return {
            "success": True,
            "ticket_id": ticket_id,
            "review_status": new_status,
            "reviewer_notes": decision.reviewer_notes
        }

    finally:
        workbook.close()
