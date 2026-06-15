import uuid
from datetime import datetime
from typing import Optional
from .models import TraceRecord

_traces: dict[str, TraceRecord] = {}


def create_trace(
    customer_id: str,
    user_input: str,
    conversation_id: Optional[str] = None,
) -> TraceRecord:
    trace_id = str(uuid.uuid4())[:8]
    conv_id = conversation_id or str(uuid.uuid4())[:8]
    trace = TraceRecord(
        trace_id=trace_id,
        conversation_id=conv_id,
        customer_id=customer_id,
        user_input=user_input,
        created_at=datetime.utcnow().isoformat(),
    )
    _traces[trace_id] = trace
    return trace


def get_trace(trace_id: str) -> Optional[TraceRecord]:
    return _traces.get(trace_id)


def get_all_traces() -> list[TraceRecord]:
    return list(_traces.values())
