from pydantic import BaseModel
from typing import Optional, List, Any
from enum import Enum
from datetime import datetime


class LoyaltyTier(str, Enum):
    STANDARD = "standard"
    SILVER = "silver"
    GOLD = "gold"
    VIP = "vip"


class OrderStatus(str, Enum):
    PENDING = "pending"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    REFUNDED = "refunded"
    CANCELLED = "cancelled"
    RETURNED = "returned"


class RefundDecision(str, Enum):
    APPROVED = "APPROVED"
    DENIED = "DENIED"
    ESCALATED = "ESCALATED"
    NEED_MORE_INFO = "NEED_MORE_INFO"


class Customer(BaseModel):
    customer_id: str
    name: str
    email: str
    loyalty_tier: str


class Order(BaseModel):
    customer_id: str
    order_id: str
    product_name: str
    category: str
    price: float
    order_date: str
    delivery_date: str
    status: str
    final_sale: bool
    damaged_reported: bool
    refund_requested: bool


class ChatRequest(BaseModel):
    customer_id: str
    message: str
    conversation_id: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    decision: Optional[str] = None
    trace_id: str
    conversation_id: str


class ToolCallRecord(BaseModel):
    tool_name: str
    inputs: dict
    outputs: Any
    success: bool
    error: Optional[str] = None
    is_retry: bool = False


class PolicyCheckRecord(BaseModel):
    rule: str
    passed: bool
    detail: str


class TraceRecord(BaseModel):
    trace_id: str
    conversation_id: str
    customer_id: str
    user_input: str
    extracted_order_id: Optional[str] = None
    tool_calls: List[ToolCallRecord] = []
    policy_checks: List[PolicyCheckRecord] = []
    final_decision: Optional[str] = None
    decision_reason: Optional[str] = None
    retries: List[dict] = []
    errors: List[str] = []
    latency_ms: float = 0
    estimated_tokens: int = 0
    model_name: str = "mock"
    prompt_injection_detected: bool = False
    created_at: str = ""


class PolicyResult(BaseModel):
    decision: RefundDecision
    reason: str
    checks: List[PolicyCheckRecord]
