import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .models import ChatRequest, ChatResponse
from .database import load_seed_data, get_all_customers, get_orders_for_customer
from .tracing import get_trace
from .agent import process_chat, MOCK_MODE, OPENAI_MODEL

app = FastAPI(
    title="AI Customer Support Agent",
    description="E-commerce refund support agent with policy enforcement",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    load_seed_data()


@app.get("/health")
def health():
    return {
        "status": "ok",
        "mock_mode": MOCK_MODE,
        "model": "mock" if MOCK_MODE else OPENAI_MODEL,
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    response_text, decision, trace = process_chat(
        customer_id=request.customer_id,
        message=request.message,
        conversation_id=request.conversation_id,
    )
    return ChatResponse(
        response=response_text,
        decision=decision,
        trace_id=trace.trace_id,
        conversation_id=trace.conversation_id,
    )


@app.get("/trace/{trace_id}")
def get_trace_endpoint(trace_id: str):
    trace = get_trace(trace_id)
    if not trace:
        raise HTTPException(status_code=404, detail="Trace not found")
    return trace.model_dump()


@app.get("/customers")
def list_customers():
    customers = get_all_customers()
    return [c.model_dump() for c in customers]


@app.get("/orders/{customer_id}")
def list_orders(customer_id: str):
    orders = get_orders_for_customer(customer_id)
    if not orders:
        customer_exists = any(c.customer_id == customer_id for c in get_all_customers())
        if not customer_exists:
            raise HTTPException(status_code=404, detail="Customer not found")
    return [o.model_dump() for o in orders]
