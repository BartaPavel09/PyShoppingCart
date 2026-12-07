# PyShoppingCart

A thread-safe shopping cart and inventory management engine written in Python 3.11+ as a university project.

**Selected Level:** Advanced (Threads + synchronization) — chosen from the project complexity tiers (Easy, Medium, Advanced).

`PyShoppingCart` models a single e-commerce store with catalog inventory, customer management, active shopping carts, discount rules, immutable order snapshots, JSON persistence, and thread-synchronized checkout.

---

## Supported Operations

- **Catalog & Customers:** Add/list/restock products (with strict integer-cent pricing and non-empty identifier validation) and register/list customers (with email validation).
- **Cart Management:** Add items, update item quantities, remove items, and enforce available stock limits without deducting inventory prematurely.
- **Discounts & Pricing:** Apply promotional percentage codes (`PercentageDiscount`) and threshold deductions (`BulkThresholdDiscount`) via `PricingEngine`.
- **Checkout & Order Lifecycle:** Atomically validate and deduct stock under a mutex lock, generate a confirmed `Order` snapshot, and reset the temporary `Cart`. Confirmed orders can also be cancelled once via `Store.cancel_order()`, restoring stock atomically.
- **Persistence:** Save and load products, customers, active carts, and orders to/from JSON with atomic temp-file replacement.
- **Reporting & Streaming:** Scan low-stock products lazily (`low_stock_scanner`), iterate order history in batches (`OrderBatchIterator`), and compute pure functional revenue/discount summaries (`generate_order_summary`).

---

## Design Choices

### Domain Models & Integer Cents (`src/pyshoppingcart/models/`)
- **`Product`**, **`Customer`**, **`Cart`** / **`CartItem`**, and **`Order`** / **`OrderItem`** encapsulate validation and state transitions inside model methods rather than acting as passive data containers.
- All monetary values (`price_cents`, `subtotal_cents`, `discount_cents`, `total_cents`) are stored and calculated strictly as **integer cents** (e.g., `$19.99` = `1999`) to avoid IEEE-754 floating-point drift.

### Pricing & Discount Stacking (`src/pyshoppingcart/pricing/`)
- `BulkThresholdDiscount` applies first against the gross subtotal.
- `PercentageDiscount` applies subsequently against the remaining balance using integer midpoint rounding.
- The final total is clamped with `max(0, balance)` so stacked discounts never produce a negative balance.

### Concurrency: Shared State, Task Ownership & Resource Cleanup (`src/pyshoppingcart/store.py`)
- **Shared State:** `Store._products`, `Store._orders`, `Store._customers`, and `Store._carts` represent shared in-memory store state accessed concurrently across worker threads.
- **Task Ownership:** Each worker thread represents an independent customer checkout or cancellation request operating on a shared `Store` instance.
- **Synchronization & Resource Cleanup:** Critical read-check-update sections (`checkout`, `cancel_order`, `restock_product`, `save_state`, `load_state`) are protected by a single `threading.Lock` (`self._inventory_lock`) acquired via Python's `with` context manager. This guarantees automatic lock release even if a domain exception (`InsufficientStockError`, `EmptyCartError`) is raised mid-operation.
- **Acceptance Scenario:** When multiple concurrent threads race to buy the last remaining unit of a product (`stock = 1`), at most one checkout succeeds, competing threads raise `InsufficientStockError`, and inventory stays strictly non-negative (`stock == 0`).

### Functional Analytics Rationale (`src/pyshoppingcart/reporting/`)
`generate_order_summary` is implemented as a **pure function** using `filter()`, `map()`, and `functools.reduce()`/`sum`:
- **Declarative Clarity:** Expresses *what* transformations are required rather than managing mutable loop accumulators.
- **Purity & No Side Effects:** Does not mutate input sequences or external state, returning deterministic summaries.
- **Thread Safety & Immutability:** Concurrent threads can run analytics safely without mutating shared accumulators.

---

## Project Structure

```
PyShoppingCart/
├── pyproject.toml              # Package metadata, dev dependencies, pytest config
├── README.md                   # Documentation, design choices, usage & limitations
├── demo.py                     # Standalone deterministic demonstration script
├── src/
│   └── pyshoppingcart/
│       ├── __init__.py         # Public exports
│       ├── exceptions.py       # Domain exception hierarchy
│       ├── store.py            # Store aggregate with threading.Lock synchronization
│       ├── cli.py              # Interactive terminal menu CLI
│       ├── models/             # Domain entities (Product, Customer, Cart, Order)
│       ├── pricing/            # Discount policies and sequential PricingEngine
│       ├── persistence/        # JSON repository, custom encoder, and object hook
│       ├── reporting/          # Generators, OrderBatchIterator, functional analytics
│       └── utils/              # Timing/logging decorators and currency formatters
└── tests/                      # Automated test suite
    ├── __init__.py
    ├── test_models.py          # Models, identifiers, state transitions, boundaries
    ├── test_pricing.py         # Discount calculation, stacking, zero-floor checks
    ├── test_persistence.py     # JSON save/load roundtrip verification
    ├── test_reporting.py       # Empty/non-empty generators, iterators, analytics
    ├── test_decorators.py      # Metadata preservation and logging side effects
    └── test_concurrency.py     # Multi-threaded race, invariant, and failure cleanup
```

---

## Installation & Setup

Requires Python 3.11+.

```bash
# Clone repository
git clone https://github.com/BartaPavel09/PyShoppingCart.git
cd PyShoppingCart

# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install package and test dependency
pip install -e ".[dev]"
```

---

## Usage & Sample Output

### Run the Scripted Demo
```bash
python demo.py
```

Sample output excerpt:
```text
---> Cart Operations & Stock Limits Validation
  Alice's Cart: Cart for customer CUST-ALICE (3 items, subtotal: $1270.00)
    - Developer Laptop x 1 = $1200.00
    - Wireless Mouse x 2 = $70.00

  Testing stock limit enforcement (Requesting 10 more Laptops when only 5 exist):
  [REJECTED AS EXPECTED] Insufficient stock for product 'PROD-01': requested 11, but only 5 available.

---> Concurrency Scenario: Racing 5 Threads for the Last Remaining GPU
  Target Product: 'Rare Collector GPU' (Initial stock = 1 unit)
  Launching 5 concurrent threads racing simultaneously...
  Concurrency Results:
    - Successful Checkouts count: 1 -> Winner: ['RACER-5']
    - Cleanly Rejected count:    4 -> Rejections: [...]
    - Final Product Stock:       0
```

### Run the Interactive CLI
```bash
python -m pyshoppingcart.cli
```

CLI options:
- `--data <path>`: Custom JSON file for state persistence (default: `store_data.json`).
- `--no-seed`: Start with an empty store instead of sample products.

### Run the Automated Test Suite
```bash
pytest -v
```

---

## Limitations

- Single-store, single-process in-memory architecture: `threading.Lock` synchronizes threads within one Python process and does not coordinate across separate OS processes or distributed hosts.
- No payment gateway integration, shipping carrier APIs, or user authentication/login flows (intentionally out of scope).
- Persistence uses local JSON files rather than a transactional SQL database, assuming the full store catalog and order history fit in memory.
