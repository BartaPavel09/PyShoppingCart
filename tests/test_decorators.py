"""Unit tests for the timing and logging decorator."""

from __future__ import annotations

import logging
import time

import pytest

from pyshoppingcart.utils import timed_operation


def test_timed_operation_logs_success_and_preserves_metadata(caplog: pytest.LogCaptureFixture) -> None:
    @timed_operation
    def slow_add(a: int, b: int) -> int:
        """Add two numbers after short sleep."""
        time.sleep(0.005)
        return a + b

    assert slow_add.__name__ == "slow_add"
    assert "Add two numbers" in (slow_add.__doc__ or "")

    with caplog.at_level(logging.INFO, logger="pyshoppingcart"):
        result = slow_add(10, 25)

    assert result == 35
    assert any("Starting" in rec.message and "slow_add" in rec.message for rec in caplog.records)
    assert any("Completed" in rec.message and "ms" in rec.message for rec in caplog.records)


def test_timed_operation_logs_failure(caplog: pytest.LogCaptureFixture) -> None:
    @timed_operation
    def failing_op() -> None:
        raise ValueError("boom")

    with caplog.at_level(logging.WARNING, logger="pyshoppingcart"):
        with pytest.raises(ValueError, match="boom"):
            failing_op()

    assert any("Failed" in rec.message and "boom" in rec.message for rec in caplog.records)
