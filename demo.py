#!/usr/bin/env python3
"""Scripted demo walking through core store features and concurrent checkout."""

from __future__ import annotations

import logging
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from pyshoppingcart.exceptions import InsufficientStockError
from pyshoppingcart.models import Customer, Product
from pyshoppingcart.pricing import BulkThresholdDiscount, PercentageDiscount, PricingEngine
from pyshoppingcart.reporting import OrderBatchIterator, generate_order_summary, low_stock_scanner
from pyshoppingcart.store import Store
from pyshoppingcart.utils import cents_to_usd


def section(title: str) -> None:
    print(f"\n--- {title} ---")


def setup_store(state_file: Path) -> Store:
    section("Catalog & Customers")
    if state_file.exists():
        state_file.unlink()

    engine = PricingEngine(
        policies=[BulkThresholdDiscount(threshold_cents=10000, discount_cents=1500, name_label="Bulk Special")]
    )
    store = Store(name="PyShoppingCart Store", persistence_file=state_file, pricing_engine=engine)

    products = [
        Product("PROD-01", "Developer Laptop", 120000, 5, "Computers"),
        Product("PROD-02", "Wireless Mouse", 3500, 20, "Peripherals"),
        Product("PROD-03", "Laptop Stand", 4500, 2, "Accessories"),
        Product("PROD-04", "Collector GPU", 80000, 1, "Hardware"),
    ]
    for product in products:
        store.add_product(product)
        print(f"  {product}")

    customers = [
        Customer("CUST-ALICE", "Alice Smith", "alice@example.com"),
        Customer("CUST-BOB", "Bob Martin", "bob@example.com"),
    ]
    for customer in customers:
        store.register_customer(customer)
        print(f"  {customer}")

    return store


def demo_cart_and_checkout(store: Store) -> str:
    section("Cart, Discounts & Checkout")
    store.add_to_cart("CUST-ALICE", "PROD-01", quantity=1)
    store.add_to_cart("CUST-ALICE", "PROD-02", quantity=2)

    cart = store.get_or_create_cart("CUST-ALICE")
    print(f"  {cart}")
    for item in cart:
        print(f"    - {item.product_name} x{item.quantity} = {cents_to_usd(item.subtotal_cents)}")

    try:
        store.add_to_cart("CUST-ALICE", "PROD-01", quantity=10)
    except InsufficientStockError as exc:
        print(f"  Stock check rejected over-request: {exc}")

    promo = PercentageDiscount(code="SPRING10", percentage=10)
    pricing = store.pricing_engine.calculate_pricing(cart, extra_policies=[promo])
    print(f"  Subtotal: {cents_to_usd(pricing.subtotal_cents)} | "
          f"Discount: -{cents_to_usd(pricing.discount_cents)} | "
          f"Total: {cents_to_usd(pricing.total_cents)}")

    order = store.checkout("CUST-ALICE", extra_policies=[promo])
    print(f"  Placed: {order}")
    print(f"  Cart empty after checkout: {cart.is_empty} | Laptop stock left: {store.get_product('PROD-01').stock}")
    return order.id


def demo_persistence(store: Store, state_file: Path, expected_order_id: str) -> None:
    section("JSON Persistence")
    store.save_state()
    print(f"  Saved state to {state_file} ({state_file.stat().st_size} bytes)")

    reloaded = Store(name="Reloaded Store", persistence_file=state_file)
    reloaded.load_state()
    restored_order = reloaded.get_order(expected_order_id)
    print(f"  Reloaded {len(reloaded.list_products())} products, {len(reloaded.list_orders())} order(s)")
    print(f"  Restored order: {restored_order}")


def demo_reporting(store: Store) -> None:
    section("Low-Stock Generator, Batch Iterator & Order Summary")
    store.add_to_cart("CUST-BOB", "PROD-03", quantity=1)
    store.checkout("CUST-BOB")

    print("  Low-stock products (stock <= 5):")
    for product in low_stock_scanner(store.list_products(), threshold=5):
        print(f"    - {product.name}: {product.stock} left")

    print("  Order batches (batch_size=1):")
    for idx, batch in enumerate(OrderBatchIterator(store.list_orders(), batch_size=1), start=1):
        print(f"    Batch {idx}: {[o.id for o in batch]}")

    print()
    print(generate_order_summary(store.list_orders()))


def demo_concurrent_checkout(store: Store) -> None:
    section("Concurrent Checkout (5 Threads, 1 GPU Left)")
    racers = [Customer(f"RACER-{i}", f"Shopper {i}", f"shopper{i}@example.com") for i in range(1, 6)]
    for customer in racers:
        store.register_customer(customer)
        store.add_to_cart(customer.id, "PROD-04", quantity=1)

    winners: list[str] = []
    rejected: list[str] = []
    barrier = threading.Barrier(len(racers))

    def worker(customer_id: str) -> None:
        barrier.wait()
        try:
            store.checkout(customer_id, use_lock=True, simulate_race_delay=0.002)
            winners.append(customer_id)
        except InsufficientStockError:
            rejected.append(customer_id)

    threads = [threading.Thread(target=worker, args=(c.id,)) for c in racers]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    stock_left = store.get_product("PROD-04").stock
    print(f"  Succeeded: {len(winners)} ({winners})")
    print(f"  Rejected (InsufficientStockError): {len(rejected)}")
    print(f"  Final GPU stock: {stock_left}")

    assert len(winners) == 1
    assert len(rejected) == len(racers) - 1
    assert stock_left == 0


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    state_file = Path("demo_store_state.json")

    try:
        store = setup_store(state_file)
        alice_order_id = demo_cart_and_checkout(store)
        demo_persistence(store, state_file, alice_order_id)
        demo_reporting(store)
        demo_concurrent_checkout(store)
    finally:
        if state_file.exists():
            state_file.unlink()


if __name__ == "__main__":
    main()
