"""The one currency every shown cost uses, at the maintainer's fixed rates."""
import pytest

from abc_harness.execution.money import jpy, to_jpy


def test_the_rates_are_the_maintainers():
    assert to_jpy({"USD": 0.006281}) == pytest.approx(1.0)
    assert to_jpy({"CNY": 0.04186}) == pytest.approx(1.0)
    assert to_jpy({"USD": 1.0, "CNY": 1.0, "JPY": 1.0}) == pytest.approx(1 / 0.006281 + 1 / 0.04186 + 1)


def test_small_amounts_keep_a_decimal_and_large_ones_a_thousands_separator():
    assert jpy(0.04) == "JPY 0.0" and jpy(12.34) == "JPY 12.3" and jpy(1234.5) == "JPY 1,234"
