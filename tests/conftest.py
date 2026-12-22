import pytest

from mevduat import pricing

BANK = pricing.Bank(100, 10, {"ticari": 52, "ihtiyac": 18, "konut": 8}, {"ticari": 90, "ihtiyac": 365, "konut": 1825})


@pytest.fixture
def market():
    return pricing.Market(
        deposit_rates={"1A": 43.0, "3A": 44.0, "6A": 43.0, "1Y+": 38.0},
        loan_rates={"ticari": 51.0, "ihtiyac": 61.0, "konut": 41.0},
        overnight=39.0,
        deposit_mix={"vadesiz": 0.16, "1A": 0.25, "3A": 0.45, "6A": 0.10, "1Y+": 0.04},
        bank=BANK,
    )
