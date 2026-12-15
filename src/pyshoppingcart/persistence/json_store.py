"""JSON file persistence repository for PyShoppingCart store state."""

from __future__ import annotations

import json
from pathlib import Path

from pyshoppingcart.models.cart import Cart
from pyshoppingcart.models.customer import Customer
from pyshoppingcart.models.order import Order
from pyshoppingcart.models.product import Product


class JsonStoreRepository:
    """Manages saving and loading store state to and from JSON files."""

    def __init__(self, file_path: str | Path) -> None:
        self.file_path = Path(file_path)

    def save(
        self,
        products: dict[str, Product],
        customers: dict[str, Customer],
        orders: dict[str, Order],
        carts: dict[str, Cart] | None = None,
    ) -> None:
        """Serialize store state to JSON using to_dict() and atomic file replacement."""
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "products": [p.to_dict() for p in products.values()],
            "customers": [c.to_dict() for c in customers.values()],
            "orders": [o.to_dict() for o in orders.values()],
            "carts": [c.to_dict() for c in (carts or {}).values()],
        }

        temp_file = self.file_path.with_suffix(".tmp")
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        temp_file.replace(self.file_path)

    def load(
        self,
    ) -> tuple[dict[str, Product], dict[str, Customer], dict[str, Order], dict[str, Cart]]:
        """Load store state from JSON and reconstruct objects with from_dict()."""
        if not self.file_path.exists():
            return {}, {}, {}, {}

        with open(self.file_path, "r", encoding="utf-8") as f:
            raw_data = json.load(f)

        products = {item["id"]: Product.from_dict(item) for item in raw_data.get("products", [])}
        customers = {item["id"]: Customer.from_dict(item) for item in raw_data.get("customers", [])}
        orders = {item["id"]: Order.from_dict(item) for item in raw_data.get("orders", [])}
        carts = {item["customer_id"]: Cart.from_dict(item) for item in raw_data.get("carts", [])}

        return products, customers, orders, carts
