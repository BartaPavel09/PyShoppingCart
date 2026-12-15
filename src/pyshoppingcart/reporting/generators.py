"""Generator utilities for PyShoppingCart."""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from pyshoppingcart.models.product import Product


def low_stock_scanner(
    products: Iterable[Product],
    threshold: int = 5,
) -> Iterator[Product]:
    """Yield products whose available stock is at or below threshold."""
    for product in products:
        if product.stock <= threshold:
            yield product
