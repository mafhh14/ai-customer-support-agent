const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export async function fetchCustomers() {
  const res = await fetch(`${API_URL}/customers`);
  if (!res.ok) throw new Error('Failed to fetch customers');
  return res.json();
}

export async function fetchOrders(customerId) {
  const res = await fetch(`${API_URL}/orders/${customerId}`);
  if (!res.ok) throw new Error('Failed to fetch orders');
  return res.json();
}

export async function sendChat(customerId, message, conversationId) {
  const res = await fetch(`${API_URL}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      customer_id: customerId,
      message,
      conversation_id: conversationId || undefined,
    }),
  });
  if (!res.ok) throw new Error('Chat request failed');
  return res.json();
}

export async function fetchTrace(traceId) {
  const res = await fetch(`${API_URL}/trace/${traceId}`);
  if (!res.ok) throw new Error('Failed to fetch trace');
  return res.json();
}

export async function fetchHealth() {
  const res = await fetch(`${API_URL}/health`);
  if (!res.ok) throw new Error('Health check failed');
  return res.json();
}
