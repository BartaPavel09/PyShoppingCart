"""Unit tests for timing and logging decorators."""

from __future__ import annotations

import logging
import time

import pytest

from pyshoppingcart.utils import log_state_transition, timed_operation


def test_timed_operation_decorator_logs_duration(caplog: pytest.LogCaptureFixture) -> None:
    @timed_operation
    def slow_add(a: int, b: int) -> int:
        """Add two numbers after short sleep."""
        time.sleep(0.005)
        return a + b

    assert slow_add.__name__ == "slow_add"
    assert "Add two numbers" in (slow_add.__doc__ or "")

    with caplog.at_level(logging.DEBUG, logger="pyshoppingcart"):
        result = slow_add(10, 25)

    assert result == 35
    assert any("Starting operation" in rec.message and "slow_add" in rec.message for rec in caplog.records)
    assert any("Completed" in rec.message and "ms" in rec.message for rec in caplog.records)


def test_log_state_transition_decorator_success_and_error(caplog: pytest.LogCaptureFixture) -> None:
    @log_state_transition("Audit")
    def do_work(x: int) -> int:
        if x < 0:
            raise ValueError("negative input")
        return x * 2

    assert do_work.__name__ == "do_work"

    with caplog.at_level(logging.INFO, logger="pyshoppingcart"):
        assert do_work(21) == 42
        assert any("[Audit] Initiating" in rec.message for rec in caplog.records)
        assert any("[Audit] Successfully completed" in rec.message for rec in caplog.records)

    caplog.clear()
    with caplog.at_level(logging.ERROR, logger="pyshoppingcart"):
        with pytest.raises(ValueError, match="negative input"):
            do_work(-1)
        assert any("[Audit] Failed" in rec.message and "negative input" in rec.message for rec in caplog.records)
