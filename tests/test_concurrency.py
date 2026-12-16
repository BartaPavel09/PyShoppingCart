"""Concurrency and thread synchronization tests for PyShoppingCart."""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor

from pyshoppingcart.exceptions import EmptyCartError, InsufficientStockError
from pyshoppingcart.models import Customer, Product
from pyshoppingcart.store import Store


def _run_race(num_threads: int = 6, stock: int = 1) -> tuple[int, int, int, list[Exception]]:
    """Run competing checkouts on a single shared product."""
    store = Store()
    product = Product("RARE-01", "Last GPU", price_cents=50000, stock=stock)
    store.add_product(product)

    for i in range(num_threads):
        customer = Customer(f"RACER-{i}", f"Shopper {i}", f"shopper{i}@race.com")
        store.register_customer(customer)
        store.add_to_cart(customer.id, product.id, quantity=1)

    winners: list[str] = []
    errors: list[Exception] = []
    barrier = threading.Barrier(num_threads)

    def worker(customer_id: str) -> None:
        barrier.wait()
        try:
            store.checkout(customer_id)
            winners.append(customer_id)
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(f"RACER-{i}",)) for i in range(num_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    return len(winners), len(errors), store.get_product(product.id).stock, errors


def test_last_item_concurrent_checkout() -> None:
    succeeded, failed, final_stock, errors = _run_race(num_threads=8, stock=1)

    assert succeeded == 1
    assert failed == 7
    assert final_stock == 0
    assert all(isinstance(exc, InsufficientStockError) for exc in errors)


def test_repeated_concurrent_races_never_oversell() -> None:
    for _ in range(5):
        succeeded, failed, final_stock, _ = _run_race(num_threads=6, stock=1)
        assert succeeded == 1
        assert failed == 5
        assert final_stock == 0


def test_lock_released_on_checkout_failure() -> None:
    store = Store()
    product = Product("P-OK", "Standard Item", price_cents=2500, stock=2)
    store.add_product(product)

    valid_1 = Customer("V1", "Valid One", "v1@example.com")
    valid_2 = Customer("V2", "Valid Two", "v2@example.com")
    empty_c = Customer("E1", "Empty Cart", "e1@example.com")
    over_c = Customer("O1", "Over Request", "o1@example.com")

    for c in (valid_1, valid_2, empty_c, over_c):
        store.register_customer(c)

    store.add_to_cart(valid_1.id, product.id, 1)
    store.add_to_cart(valid_2.id, product.id, 1)
    store.add_to_cart(over_c.id, product.id, 2)

    errors: list[Exception] = []
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(store.checkout, c.id) for c in (empty_c, valid_1, valid_2, over_c)]
        for fut in futures:
            try:
                fut.result(timeout=2.0)
            except Exception as exc:
                errors.append(exc)

    assert not store._inventory_lock.locked()
    assert any(isinstance(e, EmptyCartError) for e in errors)
    sold_units = sum(item.quantity for order in store.list_orders() for item in order.items)
    assert store.get_product(product.id).stock == 2 - sold_units
    assert store.get_product(product.id).stock >= 0
