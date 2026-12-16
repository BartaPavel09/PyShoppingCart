"""Monetary formatting utility for PyShoppingCart."""

from __future__ import annotations


def cents_to_usd(cents: int) -> str:
    """Format integer cents into a USD dollar string (e.g. 1999 -> '$19.99')."""
    sign = "-" if cents < 0 else ""
    abs_cents = abs(cents)
    dollars = abs_cents // 100
    rem = abs_cents % 100
    return f"{sign}${dollars}.{rem:02d}"
