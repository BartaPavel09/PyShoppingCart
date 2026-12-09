"""Unit tests for PyShoppingCart pricing and discount policies."""

from __future__ import annotations

import pytest

from pyshoppingcart.exceptions import DiscountError
from pyshoppingcart.models import Cart, Product
from pyshoppingcart.pricing import BulkThresholdDiscount, PercentageDiscount, PricingEngine


class TestDiscountPolicies:
    def test_percentage_discount_calculation(self) -> None:
        cart = Cart("C1")
        cart.add_item(Product("P1", "Item", 10000, 5), 1)

        promo = PercentageDiscount("SUMMER10", percentage=10)
        assert promo.is_applicable(cart, 10000)
        assert promo.calculate_discount(cart, 10000) == 1000

    def test_percentage_discount_validation(self) -> None:
        with pytest.raises(DiscountError):
            PercentageDiscount("BAD", percentage=0)
        with pytest.raises(DiscountError):
            PercentageDiscount("BAD", percentage=101)

    def test_bulk_threshold_discount(self) -> None:
        cart = Cart("C1")
        p = Product("P1", "Item", 6000, 5)
        cart.add_item(p, 1)

        threshold = BulkThresholdDiscount(threshold_cents=10000, discount_cents=1500)
        assert not threshold.is_applicable(cart, 6000)
        assert threshold.calculate_discount(cart, 6000) == 0

        cart.add_item(p, 1)
        assert threshold.is_applicable(cart, 12000)
        assert threshold.calculate_discount(cart, 12000) == 1500


class TestPricingEngine:
    def test_empty_cart_pricing(self) -> None:
        engine = PricingEngine()
        res = engine.calculate_pricing(Cart("C1"))
        assert res.subtotal_cents == 0
        assert res.discount_cents == 0
        assert res.total_cents == 0

    def test_sequential_discount_stacking(self) -> None:
        threshold = BulkThresholdDiscount(threshold_cents=10000, discount_cents=1500)
        promo = PercentageDiscount("PROMO10", percentage=10)

        engine = PricingEngine(policies=[threshold, promo])
        cart = Cart("C1")
        cart.add_item(Product("P1", "Laptop", 20000, 5), 1)

        res = engine.calculate_pricing(cart)
        assert res.subtotal_cents == 20000
        # 20000 - 1500 = 18500, then 10% of 18500 = 1850 -> total discount 3350
        assert res.discount_cents == 3350
        assert res.total_cents == 16650

    def test_zero_floor_guarantee(self) -> None:
        discount1 = BulkThresholdDiscount(threshold_cents=5000, discount_cents=5000)
        discount2 = BulkThresholdDiscount(threshold_cents=1000, discount_cents=1000)
        promo = PercentageDiscount("EXTRA50", percentage=50)

        engine = PricingEngine(policies=[discount1, discount2, promo])
        cart = Cart("C1")
        cart.add_item(Product("P1", "Item", 5000, 5), 1)

        res = engine.calculate_pricing(cart)
        assert res.subtotal_cents == 5000
        assert res.discount_cents == 5000
        assert res.total_cents == 0
