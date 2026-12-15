"""Timing and logging decorator for PyShoppingCart."""

from __future__ import annotations

import functools
import logging
import time
from typing import Any, Callable, TypeVar

logger = logging.getLogger("pyshoppingcart")

F = TypeVar("F", bound=Callable[..., Any])


def timed_operation(func: F) -> F:
    """Measure and log execution time of a function or method in milliseconds."""
    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start_time = time.perf_counter()
        func_name = getattr(func, "__qualname__", func.__name__)
        logger.info(f"Starting {func_name}")
        try:
            result = func(*args, **kwargs)
            duration_ms = (time.perf_counter() - start_time) * 1000.0
            logger.info(f"Completed {func_name} in {duration_ms:.2f} ms")
            return result
        except Exception as exc:
            duration_ms = (time.perf_counter() - start_time) * 1000.0
            logger.warning(f"Failed {func_name} after {duration_ms:.2f} ms: {exc}")
            raise

    return wrapper  # type: ignore[return-value]
