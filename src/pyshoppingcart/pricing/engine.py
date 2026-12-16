"""Pricing engine for PyShoppingCart.

Orchestrates discount policies, defines stacking precedence, and enforces the non-negative
price invariant (totals never drop below 0 cents).
"""

from __future__ import annotations

from dataclasses import dataclass

from pyshoppingcart.models.cart import Cart
from pyshoppingcart.pricing.base import DiscountPolicy
from pyshoppingcart.pricing.percentage import PercentageDiscount
from pyshoppingcart.pricing.threshold import BulkThresholdDiscount
from pyshoppingcart.utils import cents_to_usd


@dataclass(frozen=True)
class PricingResult:
    """Immutable result of a cart pricing computation."""
    subtotal_cents: int
    discount_cents: int
    total_cents: int
    discount_notes: tuple[str, ...]


def _policy_priority(policy: DiscountPolicy) -> int:
    """Apply fixed threshold discounts before percentage discounts."""
    if isinstance(policy, BulkThresholdDiscount):
        return 0
    if isinstance(policy, PercentageDiscount):
        return 1
    return 2


class PricingEngine:
    """Evaluates and combines multiple discount policies sequentially.

    Stacking Rules:
      - Ordering Precedence: Bulk/Threshold discounts apply first against gross subtotal;
        Percentage discounts apply subsequently against the remaining balance.
      - Floor Invariant: The final payable total is clamped with max(0, balance);
        discounts never exceed subtotal.
      - Integer cents arithmetic exclusively without floating point drift.
    """

    def __init__(self, policies: list[DiscountPolicy] | None = None) -> None:
        self.policies: list[DiscountPolicy] = list(policies or [])

    def calculate_pricing(
        self,
        cart: Cart,
        extra_policies: list[DiscountPolicy] | None = None,
    ) -> PricingResult:
        """Calculate complete pricing snapshot for the given cart."""
        subtotal = cart.subtotal_cents
        if subtotal <= 0:
            return PricingResult(subtotal_cents=0, discount_cents=0, total_cents=0, discount_notes=())

        all_policies = list(self.policies) + list(extra_policies or [])
        sorted_policies = sorted(all_policies, key=_policy_priority)

        current_balance = subtotal
        notes: list[str] = []

        for policy in sorted_policies:
            if current_balance <= 0:
                break
            discount_amount = policy.calculate_discount(cart, current_balance)
            if discount_amount > 0:
                actual_deduction = min(discount_amount, current_balance)
                current_balance -= actual_deduction
                notes.append(f"{policy.name}: -{cents_to_usd(actual_deduction)}")

        return PricingResult(
            subtotal_cents=subtotal,
            discount_cents=subtotal - current_balance,
            total_cents=max(0, current_balance),
            discount_notes=tuple(notes),
        )
