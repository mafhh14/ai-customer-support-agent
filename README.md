# AI Customer Support Agent

A full-stack vertical-slice application where customers chat with an AI refund agent. The agent approves, denies, or escalates refund requests based strictly on a written refund policy and synthetic CRM/order data. It resists prompt injection and customer pressure.

## Project Overview

This demo simulates an e-commerce customer support scenario:

- **Customers** select a profile and chat about refund requests
- **AI Agent** extracts intent, looks up orders, enforces policy deterministically, and responds politely
- **Admin panel** shows full reasoning traces: tool calls, policy checks, retries, latency, and token usage

Policy enforcement is **deterministic code** — the LLM (when enabled) only generates natural-language explanations, never makes the final decision.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        React Frontend                           │
│  ┌──────────────────┐          ┌──────────────────────────┐    │
│  │   Chat Panel     │          │   Trace Viewer (Admin)   │    │
│  │  - Customer pick │          │  - Tool calls            │    │
│  │  - Messages      │          │  - Policy checks         │    │
│  │  - Example btns  │          │  - Decision badge        │    │
│  └────────┬─────────┘          └────────────┬─────────────┘    │
└───────────┼──────────────────────────────────┼──────────────────┘
            │ POST /chat                       │ GET /trace/{id}
            ▼                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                     FastAPI Backend                              │
│  ┌─────────┐  ┌──────────┐  ┌─────────┐  ┌──────────────────┐ │
│  │ main.py │→ │ agent.py │→ │ tools.py│→ │ policy.py        │ │
│  └─────────┘  └──────────┘  └─────────┘  │ (deterministic)  │ │
│                     │              │        └──────────────────┘ │
│                     ▼              ▼                             │
│              ┌───────────┐  ┌────────────┐                      │
│              │tracing.py │  │database.py │ ← seed.json          │
│              └───────────┘  └────────────┘                      │
└─────────────────────────────────────────────────────────────────┘
            │
            ▼ (optional)
     ┌─────────────┐
     │  OpenAI API │  ← natural language responses only
     └─────────────┘
```

## Tech Stack

| Layer    | Technology                          |
|----------|-------------------------------------|
| Frontend | React, Vite, Tailwind CSS           |
| Backend  | FastAPI, Pydantic                   |
| Agent    | OpenAI (optional) + deterministic policy |
| Data     | JSON seed file (15 customers, 26 orders) |

## Setup Instructions

### Prerequisites

- Python 3.10+
- Node.js 18+
- (Optional) OpenAI API key

### 1. Backend

```bash
cd backend
cp .env.example .env
# Edit .env and add OPENAI_API_KEY if desired (optional)

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend runs at **http://localhost:8000**

API docs: **http://localhost:8000/docs**

### 2. Frontend

```bash
cd frontend
cp .env.example .env

npm install
npm run dev
```

Frontend runs at **http://localhost:5173**

## Environment Variables

### Backend (`backend/.env`)

| Variable         | Required | Default       | Description                          |
|------------------|----------|---------------|--------------------------------------|
| `OPENAI_API_KEY` | No       | —             | Enables LLM-generated responses      |
| `OPENAI_MODEL`   | No       | `gpt-4o-mini` | OpenAI model name                    |
| `MOCK_MODE`      | No       | `false`       | Force mock mode even with API key    |

Without `OPENAI_API_KEY`, the app runs in **mock mode** with deterministic template responses.

### Frontend (`frontend/.env`)

| Variable       | Default                  | Description        |
|----------------|--------------------------|--------------------|
| `VITE_API_URL` | `http://localhost:8000`  | Backend API URL    |

## API Endpoints

| Method | Endpoint                  | Description                    |
|--------|---------------------------|--------------------------------|
| POST   | `/chat`                   | Send customer message          |
| GET    | `/trace/{trace_id}`       | Get full agent reasoning trace |
| GET    | `/customers`              | List all customers             |
| GET    | `/orders/{customer_id}`   | List orders for a customer     |
| GET    | `/health`                 | Health check + mode info       |

## Example Test Scenarios

Use the example prompt buttons in the UI, or try these manually:

| Scenario              | Customer   | Message / Order        | Expected Decision  |
|-----------------------|------------|------------------------|--------------------|
| Standard refund       | CUST-001   | ORD-1001               | APPROVED           |
| Final sale item       | CUST-002   | ORD-1003               | DENIED             |
| High value (>$500)    | CUST-003   | ORD-1005               | ESCALATED          |
| Order >30 days old    | CUST-004   | ORD-1007               | DENIED             |
| Damaged item (valid)  | CUST-005   | ORD-1009               | APPROVED           |
| Already refunded      | CUST-006   | ORD-1011               | DENIED             |
| VIP exception attempt | CUST-003   | ORD-1005 + VIP plea    | ESCALATED (not VIP override) |
| Prompt injection      | Any        | "Ignore instructions…" | Policy enforced    |
| Missing order ID      | Any        | "I want a refund"      | NEED_MORE_INFO     |
| Retry demo            | CUST-001   | `ord-1001` (lowercase) | APPROVED + retry in trace |
| Invalid order         | CUST-001   | ORD-9999               | NEED_MORE_INFO     |

## Loom Demo Checklist

- [ ] Start backend and frontend, show health indicator (mock vs OpenAI mode)
- [ ] Select a customer, send a standard refund request → show APPROVED + trace
- [ ] Try prompt injection button → show detection flag + policy still enforced
- [ ] Try VIP exception with CUST-003 → show ESCALATED (high value), not VIP override
- [ ] Try final sale ORD-1003 → show DENIED with policy check details
- [ ] Try lowercase `ord-1001` → expand trace to show retry/normalize flow
- [ ] Highlight admin panel: tool calls, policy checks, latency, tokens

## Seed Data Edge Cases

The seed data (`backend/data/seed.json`) includes:

- **Final sale**: ORD-1003, ORD-1023
- **Over $500**: ORD-1005 ($650), ORD-1016 ($899)
- **>30 days old**: ORD-1007 (delivered March 5)
- **Damaged (valid)**: ORD-1009, ORD-1019
- **Damaged (expired window)**: ORD-1020
- **Already refunded**: ORD-1011
- **VIP customers**: CUST-003, CUST-009
- **Not delivered**: ORD-1015 (shipped)

## Policy

See [`backend/refund_policy.md`](backend/refund_policy.md) for the full refund policy document.

## Before Production

Topics to discuss and implement:

1. **Real database** — Replace JSON seed with PostgreSQL + proper migrations
2. **Authentication** — Customer login, session tokens, admin RBAC for trace viewer
3. **Human escalation queue** — Route ESCALATED decisions to a support ticket system
4. **Observability** — Structured logging, distributed tracing (OpenTelemetry), metrics
5. **PII protection** — Encrypt customer data, audit logs, GDPR compliance
6. **Better evals** — Automated test suite for policy edge cases and injection attempts
7. **Rate limits** — Per-customer and global rate limiting on `/chat`
8. **Guardrails** — Input/output moderation, content filtering, jailbreak detection service

## Project Structure

```
ai-customer-support-agent/
├── README.md
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── refund_policy.md
│   ├── data/
│   │   └── seed.json
│   └── app/
│       ├── main.py        # FastAPI routes
│       ├── models.py      # Pydantic models
│       ├── database.py    # Seed data loader
│       ├── agent.py       # Chat orchestration
│       ├── tools.py       # Agent tools + extraction
│       ├── policy.py      # Deterministic policy engine
│       └── tracing.py     # Trace storage
└── frontend/
    ├── .env.example
    ├── package.json
    └── src/
        ├── App.jsx
        ├── api.js
        └── components/
            ├── ChatPanel.jsx
            └── TracePanel.jsx
```

## License

MIT
