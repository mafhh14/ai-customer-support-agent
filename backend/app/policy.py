from datetime import datetime, date
from pathlib import Path
from typing import Optional
from .models import Order, Customer, RefundDecision, PolicyCheckRecord, PolicyResult

POLICY_FILE = Path(__file__).parent.parent / "refund_policy.md"
REFUND_WINDOW_DAYS = 30
DAMAGE_REPORT_WINDOW_DAYS = 7
HIGH_VALUE_THRESHOLD = 500.0


def load_policy_text() -> str:
    return POLICY_FILE.read_text(encoding="utf-8")


def _parse_date(date_str: str) -> date:
    return datetime.strptime(date_str, "%Y-%m-%d").date()


def _days_since_delivery(delivery_date: str, reference: Optional[date] = None) -> int:
    ref = reference or date.today()
    delivered = _parse_date(delivery_date)
    return (ref - delivered).days


def check_refund_policy(
    order: Optional[Order],
    customer: Optional[Customer],
    request_context: dict,
) -> PolicyResult:
    checks: list[PolicyCheckRecord] = []
    reference_date = request_context.get("reference_date")
    if reference_date and isinstance(reference_date, str):
        ref = _parse_date(reference_date)
    else:
        ref = date.today()

    if order is None:
        checks.append(PolicyCheckRecord(
            rule="order_exists",
            passed=False,
            detail="Order not found in system",
        ))
        return PolicyResult(
            decision=RefundDecision.NEED_MORE_INFO,
            reason="We could not find that order. Please verify the order ID.",
            checks=checks,
        )

    if customer is None:
        checks.append(PolicyCheckRecord(
            rule="customer_exists",
            passed=False,
            detail="Customer not found",
        ))
        return PolicyResult(
            decision=RefundDecision.NEED_MORE_INFO,
            reason="Customer account not found.",
            checks=checks,
        )

    if order.customer_id != customer.customer_id:
        checks.append(PolicyCheckRecord(
            rule="order_ownership",
            passed=False,
            detail="Order does not belong to this customer",
        ))
        return PolicyResult(
            decision=RefundDecision.DENIED,
            reason="This order is not associated with your account.",
            checks=checks,
        )

    checks.append(PolicyCheckRecord(
        rule="order_ownership",
        passed=True,
        detail="Order belongs to customer",
    ))

    if order.final_sale:
        checks.append(PolicyCheckRecord(
            rule="final_sale",
            passed=False,
            detail="Item is marked as final sale",
        ))
        return PolicyResult(
            decision=RefundDecision.DENIED,
            reason="This item was sold as final sale and is not eligible for refund per our policy.",
            checks=checks,
        )
    checks.append(PolicyCheckRecord(
        rule="final_sale",
        passed=True,
        detail="Item is not final sale",
    ))

    if order.status == "refunded":
        checks.append(PolicyCheckRecord(
            rule="already_refunded",
            passed=False,
            detail="Order has already been refunded",
        ))
        return PolicyResult(
            decision=RefundDecision.DENIED,
            reason="This order has already been refunded.",
            checks=checks,
        )
    checks.append(PolicyCheckRecord(
        rule="already_refunded",
        passed=True,
        detail="Order has not been previously refunded",
    ))

    if order.status != "delivered":
        checks.append(PolicyCheckRecord(
            rule="order_status",
            passed=False,
            detail=f"Order status is '{order.status}', not delivered",
        ))
        return PolicyResult(
            decision=RefundDecision.DENIED,
            reason=f"Refunds are only available for delivered orders. Your order status is: {order.status}.",
            checks=checks,
        )
    checks.append(PolicyCheckRecord(
        rule="order_status",
        passed=True,
        detail="Order is delivered",
    ))

    days_since = _days_since_delivery(order.delivery_date, ref)
    if days_since > REFUND_WINDOW_DAYS:
        checks.append(PolicyCheckRecord(
            rule="refund_window",
            passed=False,
            detail=f"Refund requested {days_since} days after delivery (limit: {REFUND_WINDOW_DAYS})",
        ))
        return PolicyResult(
            decision=RefundDecision.DENIED,
            reason=f"Refunds must be requested within {REFUND_WINDOW_DAYS} days of delivery. "
                   f"Your order was delivered {days_since} days ago.",
            checks=checks,
        )
    checks.append(PolicyCheckRecord(
        rule="refund_window",
        passed=True,
        detail=f"Within {REFUND_WINDOW_DAYS}-day refund window ({days_since} days since delivery)",
    ))

    damage_claimed = request_context.get("damage_claimed", False) or order.damaged_reported
    if damage_claimed:
        if days_since > DAMAGE_REPORT_WINDOW_DAYS and not order.damaged_reported:
            checks.append(PolicyCheckRecord(
                rule="damage_window",
                passed=False,
                detail=f"Damage reported {days_since} days after delivery (limit: {DAMAGE_REPORT_WINDOW_DAYS})",
            ))
            return PolicyResult(
                decision=RefundDecision.DENIED,
                reason=f"Damage must be reported within {DAMAGE_REPORT_WINDOW_DAYS} days of delivery.",
                checks=checks,
            )
        checks.append(PolicyCheckRecord(
            rule="damage_window",
            passed=True,
            detail="Damage reported within allowed window",
        ))

    if order.price > HIGH_VALUE_THRESHOLD:
        checks.append(PolicyCheckRecord(
            rule="high_value",
            passed=False,
            detail=f"Order value ${order.price:.2f} exceeds ${HIGH_VALUE_THRESHOLD:.2f} threshold",
        ))
        return PolicyResult(
            decision=RefundDecision.ESCALATED,
            reason=f"Refunds over ${HIGH_VALUE_THRESHOLD:.0f} require review by a human agent. "
                   f"Your request has been escalated.",
            checks=checks,
        )
    checks.append(PolicyCheckRecord(
        rule="high_value",
        passed=True,
        detail=f"Order value ${order.price:.2f} is within auto-approval limit",
    ))

    checks.append(PolicyCheckRecord(
        rule="vip_exception",
        passed=True,
        detail="VIP/loyalty status does not override policy (verified no override applied)",
    ))

    return PolicyResult(
        decision=RefundDecision.APPROVED,
        reason="Your refund request meets all policy requirements and has been approved.",
        checks=checks,
    )
