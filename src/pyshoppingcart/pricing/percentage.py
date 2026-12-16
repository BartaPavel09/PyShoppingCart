"""Percentage discount policy for PyShoppingCart."""

from __future__ import annotations

from pyshoppingcart.exceptions import DiscountError
from pyshoppingcart.models.cart import Cart
from pyshoppingcart.pricing.base import DiscountPolicy


class PercentageDiscount(DiscountPolicy):
    """Applies a percentage reduction to the remaining payable balance."""

    def __init__(self, code: str, percentage: int) -> None:
        if not isinstance(code, str) or not code.strip():
            raise DiscountError("Promo code must be a non-empty string.")
        if not (1 <= percentage <= 100):
            raise DiscountError(f"Percentage must be between 1 and 100, got {percentage}.")

        self.code: str = code.strip().upper()
        self.percentage: int = percentage

    @property
    def name(self) -> str:
        return f"PROMO:{self.code} ({self.percentage}% off)"

    def calculate_discount(self, cart: Cart, current_balance_cents: int) -> int:
        if cart.is_empty or current_balance_cents <= 0:
            return 0
        discount = (current_balance_cents * self.percentage + 50) // 100
        return min(discount, current_balance_cents)

    def __repr__(self) -> str:
        return f"PercentageDiscount(code={self.code!r}, percentage={self.percentage}%)"
