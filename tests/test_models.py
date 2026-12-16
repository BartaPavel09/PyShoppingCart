"""Unit tests for PyShoppingCart domain models and validation rules."""

from __future__ import annotations

import pytest

from pyshoppingcart.exceptions import (
    InsufficientStockError,
    InvalidIdentifierError,
    InvalidOrderStateError,
    InvalidPriceError,
    InvalidQuantityError,
)
from pyshoppingcart.models import Cart, CartItem, Customer, OrderStatus, Product
from pyshoppingcart.store import Store


def test_product_stock_and_exact_boundary() -> None:
    p = Product("P1", "Item", 1000, 10)
    p.deduct_stock(3)
    assert p.stock == 7
    p.restock(3)
    assert p.stock == 10

    p.deduct_stock(10)
    assert p.stock == 0
    assert not p.has_stock(1)

    with pytest.raises(InsufficientStockError):
        p.deduct_stock(1)


def test_product_invalid_price_and_stock_rejected() -> None:
    with pytest.raises(InvalidPriceError):
        Product("P1", "Free", 0, 5)
    with pytest.raises(InvalidPriceError):
        Product("P1", "Bool", True, 5)  # type: ignore[arg-type]
    with pytest.raises(InvalidQuantityError):
        Product("P1", "NegStock", 1000, -1)
    with pytest.raises(InvalidQuantityError):
        Product("P1", "BoolStock", 1000, True)  # type: ignore[arg-type]


def test_invalid_identifiers_and_email_rejected() -> None:
    with pytest.raises(InvalidIdentifierError):
        Product("   ", "Keyboard", 1000, 1)
    with pytest.raises(InvalidIdentifierError):
        Product("P1", "", 1000, 1)
    with pytest.raises(InvalidIdentifierError):
        Customer("", "Alice", "alice@example.com")
    with pytest.raises(InvalidIdentifierError):
        Customer("C1", "Alice", "not-an-email")


def test_cart_add_update_remove_and_iteration() -> None:
    cart = Cart("CUST-1")
    p1 = Product("P1", "Pen", 200, 10)
    p2 = Product("P2", "Notebook", 500, 5)

    cart.add_item(p1, quantity=2)
    cart.add_item(p1, quantity=3)
    cart.add_item(p2, quantity=1)

    assert len(cart) == 2
    assert cart.total_items == 6
    assert cart.subtotal_cents == 5 * 200 + 500
    assert all(isinstance(it, CartItem) for it in cart)

    cart.update_quantity("P1", 4, available_stock=10)
    assert cart.get_item("P1").quantity == 4

    cart.update_quantity("P1", 0)
    assert cart.get_item("P1") is None

    cart.clear()
    assert cart.is_empty
    assert cart.subtotal_cents == 0


def test_cart_rejects_quantity_exceeding_stock() -> None:
    cart = Cart("CUST-1")
    p = Product("P1", "Rare", 1000, 2)
    with pytest.raises(InsufficientStockError):
        cart.add_item(p, quantity=3)


def test_checkout_and_order_cancellation_flow() -> None:
    store = Store()
    p = Product("P1", "Keyboard", 5000, 3)
    c = Customer("C1", "Alice", "alice@example.com")
    store.add_product(p)
    store.register_customer(c)
    store.add_to_cart("C1", "P1", 2)

    order = store.checkout("C1")
    assert store.get_product("P1").stock == 1
    assert store.get_or_create_cart("C1").is_empty
    assert order.status == OrderStatus.CONFIRMED
    assert isinstance(order.items, tuple)

    cancelled = store.cancel_order(order.id)
    assert cancelled.status == OrderStatus.CANCELLED
    assert store.get_product("P1").stock == 3

    with pytest.raises(InvalidOrderStateError):
        store.cancel_order(order.id)
