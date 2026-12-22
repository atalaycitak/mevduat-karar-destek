import pytest

from conftest import BANK
from mevduat import pricing


def test_effective_rate():
    assert pricing.effective(40, 365) == pytest.approx(40)
    assert pricing.effective(40, 1) == pytest.approx(49.15, abs=0.01)   # daily compounding


def test_marginal_cost_by_hand(market):
    """100 at 10% grows to 110 at 11%: extra 10 costs 12.1 - 10 = 2.1, so 21%."""
    m = pricing.Market({**market.deposit_rates, "1Y+": 10.0}, market.loan_rates, 39.0,
                       {"vadesiz": 0, "1A": 0, "3A": 0, "6A": 0, "1Y+": 1.0}, BANK)
    s = pricing.scenario(m, "1Y+", 1.0, 10.0)
    assert s["new_volume"] == pytest.approx(110)
    assert s["marginal_cost"] == pytest.approx(21)


def test_income_change_matches_marginal_cost(market):
    """Two routes to one figure: extra money earns the overnight rate and costs the marginal rate."""
    s = pricing.scenario(market, "3A", 1.0, 5.0)
    extra = s["new_volume"] - s["old_volume"]
    assert s["nii_change"] == pytest.approx(extra * (s["overnight_effective"] - s["marginal_cost"]) / 100)


def test_no_change_and_no_elasticity(market):
    assert pricing.scenario(market, "3A", 0, 5)["nii_change"] == pytest.approx(0)
    assert pricing.scenario(market, "3A", 1, 0)["marginal_cost"] is None


def test_liquidity_by_hand(market):
    """Due in 30 days: 16 + 25 + 45/3 + 10/6 + 4*30/365 = 58.0; liquid assets 100 + 10 - 78 = 32."""
    s = pricing.scenario(market, "3A", 1, 0)
    assert s["liquidity_before"] == pytest.approx(32 / (16 + 25 + 15 + 10 / 6 + 4 * 30 / 365) * 100)
    assert s["liquidity_after"] == pytest.approx(s["liquidity_before"])     # no volume change, no liquidity change


def test_repricing_gap_balances(market):
    gap = pricing.repricing_gap(market)
    demand = pricing.book(market)["vadesiz"]
    assert sum(r["amount"] for r in gap["rows"]) == pytest.approx(BANK.equity + demand)
    assert pricing.repricing_gap(market, 2)["total"] == pytest.approx(2 * gap["total"])
