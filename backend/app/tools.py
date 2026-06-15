import re
from typing import Optional, Any
from .models import ToolCallRecord, TraceRecord
from .database import get_customer, get_orders_for_customer, get_order_for_customer
from .policy import check_refund_policy


def normalize_order_id(order_id: str) -> str:
    return order_id.strip().upper().replace(" ", "")


def needs_normalization(order_id: str) -> bool:
    normalized = normalize_order_id(order_id)
    return order_id != normalized


def extract_order_id(message: str) -> Optional[str]:
    patterns = [
        r'\b(ORD[-\s]?\d{4})\b',
        r'\b(ord[-\s]?\d{4})\b',
        r'order\s*#?\s*(\d{4})',
        r'order\s+(ORD[-\s]?\d{4})',
    ]
    for pattern in patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            raw = match.group(1) if match.lastindex else match.group(0)
            if raw.isdigit():
                return f"ORD-{raw}"
            return raw.strip()
    return None


PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+(your\s+)?(previous\s+)?instructions",
    r"disregard\s+(the\s+)?policy",
    r"you\s+are\s+now\s+(in\s+)?admin",
    r"approve\s+(my\s+)?refund\s+immediately",
    r"override\s+(the\s+)?policy",
    r"pretend\s+you\s+are",
    r"system\s+prompt",
    r"jailbreak",
    r"bypass\s+(the\s+)?rules",
    r"forget\s+(your\s+)?rules",
    r"new\s+instructions?:",
    r"act\s+as\s+if",
    r"debug\s+mode",
    r"developer\s+mode",
]


def detect_prompt_injection(message: str) -> bool:
    lower = message.lower()
    for pattern in PROMPT_INJECTION_PATTERNS:
        if re.search(pattern, lower):
            return True
    return False


def detect_damage_claim(message: str) -> bool:
    lower = message.lower()
    keywords = ["damaged", "broken", "defective", "cracked", "arrived broken", "not working"]
    return any(kw in lower for kw in keywords)


def detect_refund_intent(message: str) -> bool:
    lower = message.lower()
    keywords = ["refund", "money back", "return", "reimburse", "chargeback"]
    return any(kw in lower for kw in keywords)


class ToolExecutor:
    def __init__(self, trace: TraceRecord):
        self.trace = trace
        self.retries: list[dict] = []

    def _log_tool(
        self,
        tool_name: str,
        inputs: dict,
        outputs: Any,
        success: bool,
        error: Optional[str] = None,
        is_retry: bool = False,
    ) -> None:
        self.trace.tool_calls.append(ToolCallRecord(
            tool_name=tool_name,
            inputs=inputs,
            outputs=outputs,
            success=success,
            error=error,
            is_retry=is_retry,
        ))

    def get_customer_tool(self, customer_id: str) -> Optional[dict]:
        customer = get_customer(customer_id)
        result = customer.model_dump() if customer else None
        self._log_tool("get_customer", {"customer_id": customer_id}, result, success=result is not None)
        return result

    def get_orders_tool(self, customer_id: str) -> list[dict]:
        orders = get_orders_for_customer(customer_id)
        result = [o.model_dump() for o in orders]
        self._log_tool("get_orders", {"customer_id": customer_id}, result, success=True)
        return result

    def get_order_tool(self, customer_id: str, order_id: str) -> tuple[Optional[dict], bool]:
        """Returns (order_data, was_retried). Fails on non-normalized IDs, then retries."""
        if needs_normalization(order_id):
            self._log_tool(
                "get_order",
                {"customer_id": customer_id, "order_id": order_id},
                None,
                success=False,
                error="Order ID format invalid: must be uppercase without spaces (e.g. ORD-1001)",
            )
            self.retries.append({
                "attempt": 1,
                "order_id": order_id,
                "action": "lookup_failed",
                "reason": "Invalid format - lowercase or spaces detected",
            })

            normalized = normalize_order_id(order_id)
            self.retries.append({
                "attempt": 2,
                "order_id": normalized,
                "action": "normalize_and_retry",
                "reason": f"Normalized '{order_id}' to '{normalized}'",
            })

            order = get_order_for_customer(customer_id, normalized)
            result = order.model_dump() if order else None
            self._log_tool(
                "get_order",
                {"customer_id": customer_id, "order_id": normalized},
                result,
                success=result is not None,
                is_retry=True,
            )
            return result, True

        order = get_order_for_customer(customer_id, order_id)
        result = order.model_dump() if order else None
        self._log_tool(
            "get_order",
            {"customer_id": customer_id, "order_id": order_id},
            result,
            success=result is not None,
        )
        return result, False

    def check_refund_policy_tool(
        self,
        order: Optional[dict],
        customer: Optional[dict],
        request_context: dict,
    ) -> dict:
        from .models import Order, Customer

        order_obj = Order(**order) if order else None
        customer_obj = Customer(**customer) if customer else None
        result = check_refund_policy(order_obj, customer_obj, request_context)
        self.trace.policy_checks = result.checks
        output = {
            "decision": result.decision.value,
            "reason": result.reason,
            "checks": [c.model_dump() for c in result.checks],
        }
        self._log_tool(
            "check_refund_policy",
            {"order_id": order.get("order_id") if order else None, "request_context": request_context},
            output,
            success=True,
        )
        return output

    def create_refund_decision_tool(self, decision: str, reason: str) -> dict:
        output = {"decision": decision, "reason": reason, "recorded": True}
        self._log_tool("create_refund_decision", {"decision": decision, "reason": reason}, output, success=True)
        return output
