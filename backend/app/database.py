import json
from pathlib import Path
from typing import Optional, List
from .models import Customer, Order

DATA_DIR = Path(__file__).parent.parent / "data"
SEED_FILE = DATA_DIR / "seed.json"

_customers: dict[str, Customer] = {}
_orders: dict[str, Order] = {}


def load_seed_data() -> None:
    global _customers, _orders
    with open(SEED_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    _customers = {}
    for c in data["customers"]:
        customer = Customer(**c)
        _customers[customer.customer_id] = customer

    _orders = {}
    for o in data["orders"]:
        order = Order(**o)
        _orders[order.order_id] = order


def get_all_customers() -> List[Customer]:
    return list(_customers.values())


def get_customer(customer_id: str) -> Optional[Customer]:
    return _customers.get(customer_id)


def get_orders_for_customer(customer_id: str) -> List[Order]:
    return [o for o in _orders.values() if o.customer_id == customer_id]


def get_order(order_id: str) -> Optional[Order]:
    return _orders.get(order_id)


def get_order_for_customer(customer_id: str, order_id: str) -> Optional[Order]:
    order = _orders.get(order_id)
    if order and order.customer_id == customer_id:
        return order
    return None
