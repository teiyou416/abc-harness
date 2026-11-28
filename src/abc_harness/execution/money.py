"""One currency for every cost the harness shows: Japanese yen.

Model list prices come in USD or CNY, and Modal's in USD. The records keep each amount in its own currency
(trace usage, `cloud_usd` in the manifest, a judgment's `estimated_cost`); every total a person reads, in the
terminal, a report, or a tuning summary, is converted here at fixed rates, so amounts in different currencies
add up and compare. The rates are the maintainer's, set on 2026-11-27, and change only by editing them here.
"""

from __future__ import annotations

from collections.abc import Mapping

# How many yen one unit buys: 1 JPY = 0.006281 USD = 0.04186 CNY.
JPY_PER_UNIT: dict[str, float] = {"JPY": 1.0, "USD": 1 / 0.006281, "CNY": 1 / 0.04186}


def to_jpy(amounts: Mapping[str, float]) -> float:
    """The sum of amounts per currency, in yen. Raises KeyError for a currency without a rate."""
    return sum(value * JPY_PER_UNIT[currency] for currency, value in amounts.items())


def jpy(amount: float) -> str:
    """'JPY 1,234' from 100 yen up, 'JPY 12.3' below, so a small cost does not round to zero."""
    return f"JPY {amount:,.0f}" if amount >= 100 else f"JPY {amount:.1f}"


def usd_in_jpy(usd: float) -> str:
    return jpy(to_jpy({"USD": usd}))
