# PyShoppingCart

A shopping cart and inventory backend written in Python 3.11+ for a university project.

**Selected Level:** Advanced (Threads + synchronization), chosen from the Easy, Medium, and Advanced project levels.

---

## Supported Operations

- **Catalog & Customers:** Register products (integer-cent prices, non-empty IDs) and customers (valid ID, name, and email).
- **Cart Management:** Add items, change quantities, or remove items while checking available stock without reserving it early.
- **Discounts:** Combine a fixed threshold discount (`BulkThresholdDiscount`) and a percentage promo code (`PercentageDiscount`) through `PricingEngine`.
- **Checkout & Cancellation:** Validate and deduct stock under a lock, create a confirmed `Order` snapshot, and clear the temporary `Cart`. Confirmed orders can be cancelled once via `Store.cancel_order()` to restore stock.
- **JSON Persistence:** Save and reload products, customers, active carts, and orders using `JsonStoreRepository`.
- **Reporting:** Scan low-stock items lazily with `low_stock_scanner` and compute order totals with `generate_order_summary`.

---

## Design Choices

### Domain Models & Integer Cents (`src/pyshoppingcart/models/`)
- `Product`, `Customer`, `Cart` / `CartItem`, and `Order` / `OrderItem` keep validation and stock rules inside their own methods instead of acting as plain data containers.
- All prices and totals are stored as integer cents (for example `$19.99` = `1999`) to avoid floating-point rounding issues.

### Discount Stacking (`src/pyshoppingcart/pricing/`)
- `BulkThresholdDiscount` is applied first against the cart subtotal.
- `PercentageDiscount` is applied second on the remaining balance using integer rounding.
- Totals are clamped at `0` cents (`max(0, current_balance)`) so stacked discounts never go negative.

### Concurrency (`src/pyshoppingcart/store.py`)
- **Shared State:** `Store` holds `_products`, `_orders`, `_customers`, and `_carts` in memory across threads.
- **Task Ownership:** Each worker thread runs a customer `checkout` or `cancel_order` call on the shared `Store`.
- **Synchronization & Cleanup:** Critical sections (`checkout`, `cancel_order`, `save_state`, `load_state`) use `with self._inventory_lock:` (`threading.Lock`). Using `with` guarantees the lock is released automatically even when an exception like `InsufficientStockError` or `EmptyCartError` is raised.
- **Acceptance Scenario:** When multiple threads race for the last unit of a product (`stock = 1`), at most one checkout succeeds, the others raise `InsufficientStockError`, and stock stays `0`.

### Order Analytics (`src/pyshoppingcart/reporting/`)
`generate_order_summary` is a pure function built with `filter()`, `map()`, and `sum()` instead of a manual loop with mutable counters:
- It never modifies the input `orders` sequence or any external state, so the same inputs always give the same output.
- Because no shared variables are mutated during calculation, multiple threads can run reports safely at the same time.

---

## Project Structure

```
PyShoppingCart/
├── pyproject.toml              # Package metadata, dev dependencies, pytest config
├── README.md                   # Project overview, setup, usage, and design notes
├── demo.py                     # Scripted demo covering all features
├── src/
│   └── pyshoppingcart/
│       ├── __init__.py         # Public exports
│       ├── exceptions.py       # Domain exception classes
│       ├── store.py            # Store class with threading.Lock synchronization
│       ├── cli.py              # Interactive terminal menu
│       ├── models/             # Product, Customer, Cart, Order
│       ├── pricing/            # DiscountPolicy, BulkThresholdDiscount, PercentageDiscount, PricingEngine
│       ├── persistence/        # JsonStoreRepository (JSON save/load)
│       ├── reporting/          # low_stock_scanner generator and generate_order_summary
│       └── utils/              # timed_operation decorator and cents_to_usd formatter
└── tests/
    ├── __init__.py
    ├── test_models.py          # Models, validation, boundaries, order cancellation
    ├── test_pricing.py         # Discounts, stacking order, 0-cent floor
    ├── test_persistence.py     # JSON save/load roundtrip
    ├── test_reporting.py       # Empty/non-empty generator and order summary
    ├── test_decorators.py      # Decorator metadata and log output
    └── test_concurrency.py     # Last-item race, repeated trials, lock release on failure
```

---

## Installation

Requires Python 3.11+.

```bash
git clone https://github.com/BartaPavel09/PyShoppingCart.git
cd PyShoppingCart

python3 -m venv .venv
source .venv/bin/activate

pip install -e ".[dev]"
```

---

## Usage & Sample Output

### Scripted Demo
```bash
python demo.py
```

Sample output:
```text
--- Cart, Discounts & Checkout ---
  Cart for customer CUST-ALICE (3 items, subtotal: $1270.00)
    - Developer Laptop x1 = $1200.00
    - Wireless Mouse x2 = $70.00
  Stock check rejected over-request: Insufficient stock for product 'PROD-01': requested 11, but only 5 available.
  Subtotal: $1270.00 | Discount: -$140.50 | Total: $1129.50

--- Concurrent Checkout (5 Threads, 1 GPU Left) ---
  Succeeded: 1 (['RACER-5'])
  Rejected (InsufficientStockError): 4
  Final GPU stock: 0
```

### Interactive CLI
```bash
python -m pyshoppingcart.cli
```

Options:
- `--data <path>`: JSON file path for saving/loading state (default: `store_data.json`).
- `--no-seed`: Start with an empty store without sample data.

### Tests
```bash
pytest -v
```

---

## Limitations

- Single-store, single-process design: `threading.Lock` protects threads inside one Python process, not across separate processes or servers.
- No payment gateway, shipping integration, or login/authentication system (out of scope).
- Uses local JSON files instead of a SQL database, assuming the catalog and order history fit in memory.
