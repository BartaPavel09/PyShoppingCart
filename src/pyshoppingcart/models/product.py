"""Product domain model and shared validation helpers for PyShoppingCart."""

from __future__ import annotations

import time
from typing import Any

from pyshoppingcart.exceptions import (
    InsufficientStockError,
    InvalidIdentifierError,
    InvalidPriceError,
    InvalidQuantityError,
)


def require_non_empty(field_name: str, value: object) -> str:
    """Validate that an identifier or label is a non-empty string."""
    if not isinstance(value, str) or not value.strip():
        raise InvalidIdentifierError(field_name, value)
    return value.strip()


def is_strict_int(value: object) -> bool:
    """Return True if value is an int and not a boolean."""
    return isinstance(value, int) and not isinstance(value, bool)


class Product:
    """Represents an item in the store's inventory catalog.

    Invariants:
      - id and name must be non-empty strings.
      - price_cents must be a positive integer (monetary values strictly in cents).
      - stock must be a non-negative integer.
    """

    def __init__(
        self,
        id: str,
        name: str,
        price_cents: int,
        stock: int,
        category: str = "General",
    ) -> None:
        clean_id = require_non_empty("product id", id)
        clean_name = require_non_empty("product name", name)
        if not is_strict_int(price_cents) or price_cents <= 0:
            raise InvalidPriceError(price_cents)  # type: ignore[arg-type]
        if not is_strict_int(stock) or stock < 0:
            raise InvalidQuantityError(stock)  # type: ignore[arg-type]

        self.id: str = clean_id
        self.name: str = clean_name
        self.price_cents: int = price_cents
        self.stock: int = stock
        self.category: str = str(category).strip() or "General"

    def has_stock(self, requested_quantity: int) -> bool:
        """Check whether sufficient inventory exists to satisfy requested quantity."""
        if not is_strict_int(requested_quantity) or requested_quantity <= 0:
            return False
        return self.stock >= requested_quantity

    def deduct_stock(self, quantity: int, simulate_race_delay: float = 0.0) -> None:
        """Deduct inventory stock.

        When simulate_race_delay > 0, widens the read-modify-write gap to test race conditions.

        Raises:
            InvalidQuantityError: If quantity is <= 0.
            InsufficientStockError: If requested quantity exceeds available stock.
        """
        if not is_strict_int(quantity) or quantity <= 0:
            raise InvalidQuantityError(quantity)  # type: ignore[arg-type]
        if quantity > self.stock:
            raise InsufficientStockError(self.id, quantity, self.stock)

        current_stock = self.stock
        if simulate_race_delay > 0.0:
            time.sleep(simulate_race_delay)
        self.stock = current_stock - quantity

    def restock(self, quantity: int) -> None:
        """Add inventory stock.

        Raises:
            InvalidQuantityError: If quantity is <= 0.
        """
        if not is_strict_int(quantity) or quantity <= 0:
            raise InvalidQuantityError(quantity)  # type: ignore[arg-type]
        self.stock += quantity

    def to_dict(self) -> dict[str, Any]:
        """Convert product state to dictionary for JSON serialization."""
        return {
            "__type__": "Product",
            "id": self.id,
            "name": self.name,
            "price_cents": self.price_cents,
            "stock": self.stock,
            "category": self.category,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Product:
        """Construct Product instance from dictionary."""
        return cls(
            id=data["id"],
            name=data["name"],
            price_cents=int(data["price_cents"]),
            stock=int(data["stock"]),
            category=data.get("category", "General"),
        )

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Product):
            return self.id == other.id and self.name == other.name and self.price_cents == other.price_cents
        return False

    def __hash__(self) -> int:
        return hash(self.id)

    def __repr__(self) -> str:
        return (
            f"Product(id={self.id!r}, name={self.name!r}, "
            f"price_cents={self.price_cents}, stock={self.stock}, category={self.category!r})"
        )

    def __str__(self) -> str:
        dollars = self.price_cents / 100
        return f"[{self.id}] {self.name} (${dollars:.2f}) - Stock: {self.stock}"
