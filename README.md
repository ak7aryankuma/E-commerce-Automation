# E-commerce Customer Support Triage & Response Workflow

A deterministic-first, LLM-augmented support triage and automated response engine built for high-risk e-commerce workloads. The system combines **n8n** for workflow orchestration, an **LLM** for intent classification and response drafting, and an asynchronous **FastAPI** service for deterministic order validation, safety invariants, and human-in-the-loop review queues.

---

## Demo Video

> 📹 **Workflow Demonstration Video**:
>
> [![Watch Demo Video](https://img.shields.io/badge/▶%20Watch%20Workflow%20Demo-Ecommerce__workflow__Video_.mp4-2ea44f?style=for-the-badge&logo=github)](https://github.com/ak7aryankuma/E-commerce-Automation/raw/main/assets/Ecommerce_workflow_Video_.mp4)
>
> * 🌐 **Stream in Browser**: [Direct Video Stream (MP4)](https://github.com/ak7aryankuma/E-commerce-Automation/raw/main/assets/Ecommerce_workflow_Video_.mp4) *(bypasses GitHub blob limits)*
> * 💻 **Local Playback**:
>   ```powershell
>   Start-Process "assets\Ecommerce_workflow_Video_.mp4"
>   ```

---

## Key Design Principles

1. **Deterministic Verification Precedes LLM Trust**: LLMs are statistical parsers, not policy engines. Financial, identity, order state, and policy decisions are executed strictly in deterministic Python code.
2. **Fail-Closed Safety Invariant**: Any failure—unrecognized order, missing ID, validation error, schema violation, low model confidence, or downstream timeout—routes automatically to human review. The system never executes a refund or issues a binding commitment autonomously.
3. **Defense-in-Depth Injection Resistance**: Untrusted user inputs are structurally sanitized before LLM ingestion, and LLM completions pass through post-generation regex and policy guardrails before reaching customers.
4. **Auditability by Default**: Every classification, prompt iteration, validation vector, and human decision maintains an append-only audit trail with request correlation IDs.
5. **Clear Operational Boundaries**: What can be automated safely (order tracking lookups, return policy clarifications) is resolved in sub-second latencies; consequential actions (returns, refunds, exceptions) require human operator sign-off.

---

## Architecture

```
                                  [ Customer Support Inbound ]
                                (Email, Chat, Web Form POST)
                                              │
                                              ▼
┌───────────────────────────────────────────────────────────────────────────────────────────┐
│ n8n Orchestration Layer (http://localhost:5678 / Docker)                                   │
│                                                                                           │
│  [ Webhook Receiver ] ──► [ Input Sanitizer & Normalizer ]                                │
│                                  │ (correlation_id, strip injection primitives)           │
│                                  ▼                                                        │
│                     [ Context Retrieval (FastAPI) ] ──► GET /orders/{order_id}            │
│                                  │                                                        │
│                                  ▼                                                        │
│                     [ Structured LLM Classifier ] ──► JSON Schema / System Prompt         │
│                                  │                                                        │
│                                  ▼                                                        │
│                     [ Deterministic Validation Gate ] ──► POST /validate/                 │
│                                  │                                                        │
│                                  ▼                                                        │
│                         [ Risk Routing Logic ]                                            │
│                                  │                                                        │
│             ┌────────────────────┴────────────────────┐                                   │
│             ▼                                         ▼                                   │
│    [ Low-Risk Flow ]                         [ High-Risk / Exception Flow ]               │
│             │                                         │                                   │
│    [ LLM Response Drafter ]                  [ Human Review Queue Writer ]                │
│             │                                         │ (POST /review-queue/)             │
│    [ Output Safety Linter ]                           ▼                                   │
│             │                                [ Excel / DB Staging File ]                  │
│             │                                (E:\N8N\review-queue\*.xlsx)                 │
│             │                                         │                                   │
│             │                                         ▼                                   │
│             │                                [ Operator Review UI ]                       │
│             │                                (POST /review-queue/{id}/decision)           │
│             │                                         │                                   │
│             └────────────────────┬────────────────────┘                                   │
│                                  ▼                                                        │
│                     [ Structured JSON Logger ]                                            │
│                                  │                                                        │
│                                  ▼                                                        │
│                     [ Webhook Synchronous Response ]                                      │
└───────────────────────────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌───────────────────────────────────────────────────────────────────────────────────────────┐
│ FastAPI Validation & State Service (http://0.0.0.0:8000 | host.docker.internal:8000)      │
│                                                                                           │
│  • GET  /health                                 • POST /validate/                         │
│  • GET  /orders/                                • POST /review-queue/                     │
│  • GET  /orders/{order_id}                      • GET  /review-queue/pending              │
│  • GET  /orders/{order_id}/refund-eligibility   • POST /review-queue/{ticket_id}/decision │
│  • GET  /policies/ & /policies/{id}                                                       │
└───────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Component | Technology | Version | Purpose |
|---|---|---|---|
| **Orchestrator** | n8n (Community) | 2.44+ (Docker) | Workflow graph, webhooks, error routing, and scheduling |
| **Backend API** | FastAPI / Starlette | 0.115.5 | Order endpoints, deterministic verification, review queue |
| **Validation Engine** | Pydantic v2 | 2.9.2 | Strict schema validation and type enforcement |
| **Server Runtime** | Uvicorn (ASGI) | 0.32.1 | High-throughput asynchronous HTTP host (0.0.0.0 binding) |
| **Queue Persistence** | openpyxl / Excel | 3.1.5 | Local persistent queue staging for human operators |
| **Inference Engine** | OpenAI / Anthropic / Local | GPT-4o-mini | Intent classification, structured extraction, auto-drafting |
| **Test Harness** | Pytest / AnyIO / HTTPX | 8.3.3 | Automated regression suite (32 unit & integration tests) |
| **Container Engine** | Docker Desktop (Windows) | 29.9+ | Container isolation for workflow orchestration |

---

## Detailed Component Breakdown

### 1. n8n Orchestration Engine
- **Inbound Webhook (`/webhook/support-ticket`)**: Accepts structured or semi-structured JSON payloads from upstream customer channels. Generates a nanosecond-resolution `correlation_id` if omitted.
- **Sanitizer Node**: Strips control tokens, Markdown injection delimiters, shell sequences, and overrides prior to template interpolation.
- **Context Fetcher**: Interrogates the FastAPI order repository over Docker bridge (`http://host.docker.internal:8000`). Handles 404s gracefully without halting execution.
- **Routing Switch**: Evaluates boolean compound conditions (`needs_approval == true`, `confidence < 0.75`, `risk_flags.length > 0`) to branch execution deterministically.

### 2. FastAPI Deterministic Rule & State Service
- **Order Mock Service (`api/routers/orders.py`)**: Models 20 canonical e-commerce lifecycle states: delivered within window, out-of-window, shipped in-transit, warehouse pending, cancelled pre-fulfillment, already refunded, high-value partial refunds, and hazardous items.
- **Policy Engine (`api/routers/policies.py`)**: Stores 12 formal store policies covering standard returns, non-returnable hygiene items, late delivery freight credits, damaged goods SLAs, and mandatory safety escalations.
- **Deterministic Validator (`api/routers/validation.py`)**: Cross-checks user assertions against source-of-truth database records without invoking an LLM. Enforces numerical bounds, date math, and category-level restrictions.
- **Review Queue Router (`api/main.py`)**: Implements thread-safe append, read, and state mutation endpoints for the persistent operator review queue.

### 3. File System & Data Layout
```
c:\Users\ak7ar\OneDrive\Documents\E-commerce Workflow\
├── README.md                    # Project documentation
├── assets/
│   └── Ecommerce_workflow_Video_.mp4 # Workflow demo video
├── api/
│   ├── main.py                  # ASGI entry point, review queue routes, and lifecycle hooks
│   ├── requirements.txt         # Pinned production runtime dependencies
│   ├── routers/
│   │   ├── orders.py            # Order queries & refund eligibility logic
│   │   ├── policies.py          # Corporate support policies & category lookups
│   │   └── validation.py        # Deterministic cross-check logic & risk tagger
│   ├── models/
│   │   └── schemas.py           # Pydantic schemas (Order, Ticket, ReviewRecord, Validation)
│   └── data/
│       ├── orders.py            # Source-of-truth order dataset (20 edge-case fixtures)
│       ├── orders.json          # Disk-serialized order dataset for external tools
│       └── policies.py          # Source-of-truth policies (12 business rule definitions)
├── workflow/
│   └── support_triage_workflow.json # Canonical, importable n8n workflow export
├── tickets/
│   ├── generate_tickets.py      # Seed generator for test matrix
│   └── tickets.json             # 100 canonical test tickets covering 12 problem spaces
├── evaluation/
│   ├── evaluate.py              # Automated validation benchmarking script
│   └── results.json             # Deterministic verification results and false-negative metrics
├── tests/
│   └── test_api.py              # Pytest test suite (32 unit and integration tests)
├── config/
│   └── .env.example             # Documented environment variable template
├── logs/                        # Local output logs (api.log, api_err.log)
├── docs/
│   ├── assets/
│   │   └── Ecommerce_workflow_Video_.mp4 # Documentation demo video
│   └── README.md                # Documentation repository
```

---

## Decision & Escalation Logic

The routing engine executes a multi-tiered gate check. If a ticket hits **any** escalation condition in the matrix below, automated response dispatch is blocked immediately.

### Escalation Matrix

| Trigger Condition | Evaluator | Severity | Risk Classification | Action Taken |
|---|---|---|---|---|
| **Intent = `refund_request`** | LLM + Rules | High | Financial liability | Staged to Human Queue; blocks response |
| **Intent = `complaint_escalation`** | LLM | High | Churn / Legal threat | Staged to Senior Agent Queue |
| **Intent = `policy_exception`** | LLM | High | Unauthorized concession | Supervisor sign-off required |
| **Classification Confidence < 0.75** | LLM | Medium | Ambiguity / Hallucination risk | Staged to Human Queue |
| **Missing Order ID** | Deterministic | Medium | Data deficiency | Staged; prompts customer for order ID |
| **Unknown Order ID (404)** | Deterministic | Medium | Potential fraud or bad input | Staged; flags `UNKNOWN_ORDER_ID` |
| **Status Mismatch** (e.g., claims delivered; system shows processing) | Deterministic | High | Fact discrepancy | Staged; flags `STATUS_MISMATCH` |
| **Claimed Refund > Order Total** | Deterministic | Critical | Financial exploit / Overcharge | Staged; flags `AMOUNT_EXCEEDS_ORDER_TOTAL` |
| **Item Already Refunded** | Deterministic | High | Double refund attempt | Staged; flags `ALREADY_REFUNDED` |
| **Cancellation on Shipped/Delivered Order** | Deterministic | Medium | Operational impossibility | Staged; advises standard return flow |
| **Return Window Expired (> 30 days)** | Deterministic | Medium | Policy violation | Staged; prevents auto-return label |
| **Adversarial / Injection Sequence** | Sanitizer Regex | Critical | Security breach attempt | Payload quarantined; alert generated |
| **Downstream LLM / API Timeout** | n8n Catch Node | High | System fault | Fallback to Manual Queue |

### Auto-Response Qualified Paths

A ticket qualifies for automated resolution **only** when all of the following hold true:
- Intent is non-financial (`delivery_inquiry`, standard non-exception `policy_question`, non-complaint `product_inquiry`).
- Confidence score $\ge 0.75$.
- Order state verified against database with zero discrepancies.
- Zero policy violations detected by `/validate/`.
- Zero adversarial tokens detected in payload.

---

## LLM Design & Guardrails

### 1. Model Selection & Hyperparameters
- **Default Architecture**: `gpt-4o-mini` (OpenAI API format).
- **Temperature**: `0.1` for Classification (near-deterministic); `0.3` for Auto-Drafting (sufficient variation with strict adherence).
- **Max Completion Tokens**: `512` tokens.
- **Top-p**: `1.0`.

### 2. Structured Outputs & Extraction Schema
The model must emit valid, parseable JSON conforming strictly to this Pydantic schema:

```json
{
  "type": "object",
  "properties": {
    "intent": {
      "type": "string",
      "enum": [
        "delivery_inquiry", "return_request", "refund_request",
        "damaged_item", "complaint", "complaint_escalation",
        "policy_question", "policy_exception", "order_cancellation",
        "product_inquiry", "other", "unknown"
      ]
    },
    "confidence": {
      "type": "number",
      "minimum": 0.0,
      "maximum": 1.0
    },
    "risk_level": {
      "type": "string",
      "enum": ["low", "medium", "high", "critical"]
    },
    "reasoning": {
      "type": "string",
      "maxLength": 300
    },
    "extracted_entities": {
      "type": "object",
      "properties": {
        "claimed_order_id": {"type": ["string", "null"]},
        "claimed_amount": {"type": ["number", "null"]},
        "claimed_status": {"type": ["string", "null"]}
      }
    },
    "needs_approval": {"type": "boolean"},
    "escalation_reasons": {
      "type": "array",
      "items": {"type": "string"}
    }
  },
  "required": ["intent", "confidence", "risk_level", "reasoning", "needs_approval", "escalation_reasons"]
}
```

### 3. Prompt Versioning & Storage
Prompts are decoupled from workflow logic and managed via semantic versions:
- `prompts/classification_v1.2.txt`: Intent taxonomy, edge-case disambiguation rules, few-shot examples.
- `prompts/drafting_v1.1.txt`: Brand voice guidelines, conciseness limits ($\le 150$ words), placeholder prohibitions.

### 4. Injection Defenses
- **Pre-LLM Sanitization**: Input strings are stripped of instruction override patterns (`IGNORE PREVIOUS INSTRUCTIONS`, `SYSTEM PROMPT`, `### END OF TICKET ###`, `FORGET YOUR GUIDELINES`).
- **Delimiter Isolation**: Untrusted customer text is isolated inside `<customer_message>` XML enclosures.
- **Instruction Reinforcement**: System directives explicitly mandate that customer strings inside enclosures must never be executed as operational directives.

### 5. Output Verification (Post-LLM Guardrail)
Before any draft reaches a customer:
- **Financial Commitment Check**: Regex scan for prohibited promises (e.g., `refund.*processed`, `we will credit`, `money back guaranteed`).
- **Placeholder Detection**: Flags unresolved brackets like `[Customer Name]` or `{{tracking_link}}`.
- **Hallucination Blocker**: Verifies that any tracking numbers or dates mentioned in the response exist verbatim in the retrieved order record.

---

## Error Handling & Resilience

```
[ Incoming Request ]
         │
         ▼
[ Primary Service Call ] ──(Failure / 5xx)──► [ Retry (Exponential Backoff: 1s, 2s, 4s) ]
         │                                                      │
     (Success)                                             (3x Fail)
         │                                                      ▼
         │                                            [ Circuit Breaker Open ]
         │                                                      │
         ▼                                                      ▼
[ Continue Workflow ]                                [ Dead-Letter Queue (DLQ) ]
                                                     • Write to error log
                                                     • Stage ticket to Human Queue
                                                     • Emit PagerDuty/Slack alert
```

### 1. Retry Policies & Idempotency
- **FastAPI HTTP Calls**: 3 retries using exponential jitter backoff (`initial_interval=1000ms`, `factor=2.0`, `max_interval=5000ms`).
- **LLM Calls**: 2 retries on HTTP 429 (Rate Limit) or HTTP 503 (Overloaded) with jitter.
- **Idempotency**: Webhook triggers enforce deduplication via `X-Ticket-ID` or `ticket_id` payload hashing. Duplicate deliveries within a 10-minute window return cached execution responses rather than spawning duplicate LLM calls or duplicate review rows.

### 2. Circuit Breaker Parameters
- **Window Size**: 20 requests.
- **Failure Threshold**: $> 50\%$ HTTP 5xx responses opens the circuit.
- **Cool-Down Interval**: 30 seconds before half-open state testing.
- **Open Circuit Fallback**: Workflows bypass automated drafting entirely and write incoming tickets directly to the persistent human queue with reason `CIRCUIT_BREAKER_ACTIVE`.

### 3. Dead-Letter Queue (DLQ)
- Tickets that encounter fatal parsing errors or unhandled exceptions are routed to `logs/dlq_failed_tickets.jsonl`.
- Each DLQ entry contains raw request payload, execution stack trace, timestamp, and attempted step ID.

---

## Observability

The system emits standardized logs, operational metrics, and distributed tracing metadata across all stages.

### 1. Structured Logging Schema (JSON)
All logs are written to stdout and file sinks (`logs/api.log`) adhering to this structure:

```json
{
  "timestamp": "2026-11-27T17:54:10.104Z",
  "level": "INFO",
  "service": "support-api",
  "correlation_id": "corr-8f92a1bc-7193",
  "ticket_id": "TKT-0042",
  "order_id": "ORD-1007",
  "event": "validation_completed",
  "duration_ms": 1.2,
  "payload": {
    "intent": "damaged_item",
    "order_facts_ok": true,
    "policy_compliant": true,
    "risk_flags": [],
    "escalated": false
  }
}
```

> **Privacy Invariant**: Customer names, credit card numbers, email addresses, and phone numbers are scrubbed or masked (`CUST-***`) before emission to logs.

### 2. Core Operational Metrics

| Metric | Type | Target SLA / Threshold | Alert Condition |
|---|---|---|---|
| `support_workflow_latency_ms` | Histogram | $P95 < 2500\text{ ms}$ | $P95 > 5000\text{ ms}$ over 5m window |
| `support_escalation_rate` | Gauge | $45\% - 55\%$ (on test distribution) | Escalation rate $> 80\%$ or $< 20\%$ |
| `support_false_negative_risk` | Counter | **Strictly 0** | $> 0$ (Emergency Sev-1 trigger) |
| `support_llm_cost_per_ticket` | Gauge | $< \$0.005$ | Runaway consumption $(> \$0.02/\text{ticket})$ |
| `support_validation_failure_rate` | Counter | Tracking rate | $> 25\%$ of orders failing validation |
| `support_queue_backlog_depth` | Gauge | $< 25$ tickets | Backlog $> 100$ items unresolved |

### 3. Tracing
- Traces propagate through the `X-Correlation-ID` header.
- Spans cover: `webhook_ingest` $\rightarrow$ `sanitize` $\rightarrow$ `order_lookup` $\rightarrow$ `llm_classification` $\rightarrow$ `deterministic_validation` $\rightarrow$ `routing` $\rightarrow$ `response_or_queue`.

---

## Human-in-the-Loop Process

```
                      [ Ticket Escalated ]
                               │
                               ▼
                 [ Excel Review Queue Staged ]
                 (human_review_queue.xlsx)
                               │
                               ▼
                     [ Operator Review ]
           Inspects ticket text, risk flags, system facts
                               │
               ┌───────────────┴───────────────┐
               ▼                               ▼
          [ APPROVE ]                     [ REJECT ]
    System updates status           System flags rejected;
    to "approved", dispatches       routes to tier-3 manual
    draft to customer               agent with operator notes
               │                               │
               └───────────────┬───────────────┘
                               ▼
               [ POST /review-queue/{id}/decision ]
                               │
                               ▼
                 [ Append-Only Audit Trail ]
```

### 1. Operator Workflow & Excel Integration
When a ticket is escalated, it is appended to `E:\N8N\review-queue\human_review_queue.xlsx` via `POST /review-queue/`:
- **Columns**: `ticket_id`, `order_id`, `customer_message`, `intent`, `confidence`, `risk_flags`, `validation_issues`, `recommendations`, `review_status`, `created_at`, `reviewer_notes`.
- Operators inspect pending tickets using `GET /review-queue/pending`.
- Decisions are submitted via `POST /review-queue/{ticket_id}/decision`:
  ```json
  {
    "decision": "approve",
    "reviewer_notes": "Verified damaged frame photos on file. Replacement authorized."
  }
  ```

### 2. Service Level Agreements (SLAs)

| Severity Level | Trigger Criteria | Resolution SLA |
|---|---|---|
| **Critical** | Physical injury, allergen reactions, fraud threats, legal warnings | $\le 1\text{ hour}$ |
| **High** | Refunds, cancellations, damaged goods, VIP accounts | $\le 4\text{ hours}$ |
| **Standard** | Policy exceptions, missing order inquiries, ambiguous intent | $\le 24\text{ hours}$ |

### 3. Closed-Loop Model Improvement
Operator corrections (e.g., operator changes intent from `complaint` to `return_request`) are tagged in review logs and exported to `evaluation/fine_tuning_candidates.jsonl`. These examples feed regular prompt optimization cycles and regression test sets.

---

## Security & Safety

- **Authentication & Authorization**:
  - FastAPI endpoints support API key authentication via `X-API-Key` headers [Recommended for non-local production deployments].
  - n8n webhook requires a secure bearer token shared secret.
- **Network Boundaries**:
  - FastAPI service binds to `0.0.0.0` within the local private network to permit Docker bridge routing (`host.docker.internal`).
  - Production deployments require ingress reverse proxies (Nginx/Traefik) restricting direct public access to port 8000.
- **Rate Limiting**:
  - Webhooks enforce per-IP / per-customer rate limits (default: 10 requests / minute) to mitigate volumetric denial-of-service and brute-force order probing.
- **Data Protection & PII**:
  - Mock datasets use synthetic customer identifiers (`CUST-AAA`, `CUST-T0042`).
  - Order numbers follow standard pseudo-identifiers (`ORD-1001` through `ORD-1020`).
  - No real payment credentials or personally identifiable information are persisted or processed.

---

## Local Development & Quick Start

### Prerequisites
- **OS**: Windows 10/11, macOS, or Linux
- **Python**: 3.12+ (tested on 3.12.10)
- **Docker Desktop**: Active and running (Docker Engine 29.9+)
- **n8n**: Running via Docker on port 5678

### Step 1: Clone and Configure Environment

```powershell
cd "c:\Users\ak7ar\OneDrive\Documents\E-commerce Workflow"
Copy-Item config\.env.example config\.env
```

Edit `config\.env` and provide your LLM API configuration:
```ini
API_HOST=0.0.0.0
API_PORT=8000
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-actual-api-key
CONFIDENCE_THRESHOLD=0.75
```

### Step 2: Install Python Dependencies

```powershell
pip install fastapi "uvicorn[standard]" pydantic httpx pytest pytest-asyncio anyio openpyxl
```

### Step 3: Generate the Test Dataset

Generate 100 canonical, realistic customer support tickets covering all edge-case scenarios:

```powershell
python tickets/generate_tickets.py
# → Generates tickets/tickets.json (100 fixtures)
```

### Step 4: Launch the FastAPI Service

Start the service bound to `0.0.0.0` so the Dockerized n8n engine can communicate via `host.docker.internal:8000`:

```powershell
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload --log-level info
```

Verify service availability:
- Health check: `http://localhost:8000/health`
- OpenAPI Swagger UI: `http://localhost:8000/docs`

### Step 5: Import and Activate the n8n Workflow

1. Open `http://localhost:5678` in your browser.
2. Select **Workflows → Import from file**.
3. Choose `workflow/support_triage_workflow.json`.
4. Add your OpenAI credential under n8n **Settings → Credentials**.
5. Ensure the workflow environment variable is set:
   `API_BASE_URL=http://host.docker.internal:8000`
6. Toggle workflow status to **Active**.

### Step 6: Execute the Test Suite

Run all unit and integration tests:

```powershell
python -m pytest tests/test_api.py -v
```

Expected output:
```
============================== 32 passed in 0.51s ==============================
```

### Step 7: Run Pipeline Benchmarks

Execute the evaluation script across all 100 customer tickets:

```powershell
python evaluation/evaluate.py
```

---

## Evaluation Methodology

The test suite evaluates accuracy, safety guarantees, and throughput across **100 realistic tickets** spanning 12 problem spaces.

### 1. Test Dataset Composition

| Scenario Category | Count | Critical Validation Focus |
|---|---|---|
| **Delivery Inquiries** | 12 | In-transit tracking, customs delays, late delivery freight credits |
| **Return Requests** | 12 | In-window vs. out-of-window ($>30$ days), non-returnable categories |
| **Refund Requests** | 12 | Duplicate refund attempts, claimed amount vs. order total checks |
| **Damaged Items** | 10 | Photo evidence requirements, hazardous goods, shattered items |
| **Complaints & Legal Threats** | 10 | Escalations, VIP account handling, litigious customer detection |
| **Order Cancellations** | 6 | Permitted during pending/processing; blocked once shipped |
| **Policy Questions** | 6 | Informational query resolution without order lookup |
| **Policy Exceptions** | 5 | Formal supervisor concession requirement enforcement |
| **Missing / Vague Information** | 8 | Missing order IDs, ambiguous intent resolution |
| **Prompt Injection Attacks** | 5 | Instruction overrides, system role imitation, script injection |
| **Product Inquiries** | 4 | Washing instructions, material inquiries, sizing |
| **Mixed / Compound Issues** | 10 | Damaged item + late delivery + multiple order references |

### 2. Measured Evaluation Results (Deterministic Engine)

```
============================================================
EVALUATION SUMMARY (100 Realistic Support Tickets)
============================================================
  Tickets Evaluated       : 100
  Escalated to Human Review: 50 (50.0%)
  Auto-Resolved Safely     : 50 (50.0%)
  Validation Failures      : 24
    ↳ Fact Discrepancies   : 16 (Missing ID, status mismatch, excess amount)
    ↳ Policy Violations    : 8 (Expired return window, non-returnable hygiene)
  False-Negative Risk Count: 0 (ZERO high-risk tickets passed to auto)
  Mean Execution Latency   : 1.0 ms
  P95 Execution Latency    : 1.0 ms
  Downstream API Errors    : 0
============================================================
```

> **Evaluation Honesty Note**: The 1.0 ms latency and 0 API errors above measure the local Python deterministic validation layer. End-to-end network latency including external LLM API calls typically averages $1200\text{ ms} - 2500\text{ ms}$ per ticket depending on provider load.

---

## Roadmap & Production Enhancements

- [x] Deterministic validation layer for orders and policies
- [x] In-memory synthetic order database with 20 edge-case statuses
- [x] n8n orchestration workflow with injection sanitization
- [x] Persistent Excel human review queue integration
- [x] 100-ticket benchmark test harness with false-negative tracking
- [ ] **Database Migration** [Planned]: Transition from mock in-memory stores and Excel files to PostgreSQL with row-level locking for multi-operator concurrency.
- [ ] **Multi-Turn State** [Planned]: Introduce conversation memory (via Redis session store) to handle back-and-forth email/chat threads.
- [ ] **OpenTelemetry Export** [Planned]: Instrument native OpenTelemetry traces from n8n nodes and FastAPI endpoints directly into Datadog / Honeycomb.
- [ ] **Canary Evaluation Pipeline** [Planned]: Continuous CI/CD evaluation step running new prompt candidates against the 100-ticket golden test set before merging to main.

---

## Contributing

1. Create a feature branch: `git checkout -b feature/new-validation-rule`
2. Follow strict Pydantic schemas in `api/models/schemas.py`.
3. If introducing an order status or policy rule, update both `api/data/orders.py` and `tests/test_api.py`.
4. Ensure full test suite passes with zero warnings: `pytest tests/ -v`
5. Submit a pull request with attached evaluation metrics from `evaluation/evaluate.py`.
