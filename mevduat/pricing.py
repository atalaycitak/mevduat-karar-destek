"""Deposit pricing arithmetic. Pure functions: no database, no network, no AI.

Every rate is first turned into an effective annual rate. A 3-month deposit at 44% and an overnight
rate of 39% are not comparable as quoted, because the overnight rate compounds every day.
"""
from dataclasses import dataclass

DAYS = {"1A": 30, "3A": 90, "6A": 180, "1Y+": 365}
LABELS = {"1A": "1 aya kadar", "3A": "3 aya kadar", "6A": "6 aya kadar", "1Y+": "1 yıl ve daha uzun"}

LOAN_COMPOUNDING_DAYS = 30                                      # instalments are paid monthly


def effective(rate: float, days: int) -> float:
    """Quoted simple annual rate (%) with a term in days -> effective annual rate (%)."""
    return ((1 + rate / 100 * days / 365) ** (365 / days) - 1) * 100


@dataclass(frozen=True)
class Bank:
    """Balance sheet in billion TL. The numbers come from the database, see balance.py."""
    deposits: float
    equity: float
    loans: dict[str, float]
    loan_repricing_days: dict[str, int]


def bank_from_rows(rows: list[dict]) -> Bank:
    """Build the balance sheet from the rows of balance.sql."""
    amount = {r["item"]: r["amount"] for r in rows}
    days = {r["item"]: r["reprice_days"] for r in rows if r["reprice_days"]}
    return Bank(amount["mevduat"], amount["ozkaynak"], {k: amount[k] for k in days}, days)


@dataclass(frozen=True)
class Market:
    deposit_rates: dict[str, float]
    loan_rates: dict[str, float]
    overnight: float
    deposit_mix: dict[str, float]    # shares including "vadesiz"; they add up to 1
    bank: Bank


def market_from_rows(rows: list[dict], bank: Bank) -> Market:
    """Build the market picture from the rows of latest.sql."""
    pick = lambda kind: {r["bucket"]: r["value"] for r in rows if r["kind"] == kind}
    volumes = pick("deposit_volume")
    total = sum(volumes.values())
    return Market(pick("deposit_rate"), pick("loan_rate"), pick("overnight")[None],
                  {k: v / total for k, v in volumes.items()}, bank)


def book(m: Market) -> dict[str, float]:
    """Deposits by maturity: the bank's own total, split with the real maturity mix of the sector."""
    return {k: m.bank.deposits * share for k, share in m.deposit_mix.items()}


def due_in_30_days(deposits: dict[str, float]) -> float:
    """Deposits that customers could withdraw within 30 days.

    Demand deposits count in full. Term deposits are assumed to mature evenly over their term.
    This is a simple stress view, not the regulatory liquidity coverage ratio.
    """
    return sum(v * (1.0 if k == "vadesiz" else min(1.0, 30 / DAYS[k])) for k, v in deposits.items())


def income(m: Market, deposits: dict[str, float], rates: dict[str, float]) -> dict[str, float]:
    """Net interest income over a year (billion TL) if every balance rolls over at the same rate."""
    loans = sum(m.bank.loans.values())
    liquid = sum(deposits.values()) + m.bank.equity - loans             # what is not lent sits overnight
    earned = sum(v * effective(m.loan_rates[k], LOAN_COMPOUNDING_DAYS) for k, v in m.bank.loans.items()) / 100
    earned += liquid * effective(m.overnight, 1) / 100           # negative = overnight borrowing
    paid = sum(v * effective(rates[k], DAYS[k]) for k, v in deposits.items() if k != "vadesiz") / 100
    nii = earned - paid
    return {"nii": nii, "nim": nii / (loans + liquid) * 100, "liquid": liquid,
            "loan_to_deposit": loans / sum(deposits.values()) * 100,
            "liquidity": liquid / due_in_30_days(deposits) * 100}


def scenario(m: Market, bucket: str, change: float, elasticity: float) -> dict[str, float]:
    """Change the rate of one bucket by `change` points.

    elasticity: how many percent the bucket's volume grows per +1 point (an assumption the user sets).
    """
    base = book(m)
    r0, r1 = m.deposit_rates[bucket], m.deposit_rates[bucket] + change
    v0 = base[bucket]
    v1 = v0 * max(0.0, 1 + elasticity / 100 * change)
    before = income(m, base, m.deposit_rates)
    after = income(m, {**base, bucket: v1}, {**m.deposit_rates, bucket: r1})
    e0, e1 = effective(r0, DAYS[bucket]), effective(r1, DAYS[bucket])
    # Marginal cost: the new rate is paid on the old money too, not only on the new money.
    marginal = (v1 * e1 - v0 * e0) / (v1 - v0) if abs(v1 - v0) > 1e-9 else None
    return {
        "old_rate": r0, "new_rate": r1, "old_effective": e0, "new_effective": e1,
        "old_volume": v0, "new_volume": v1,
        "overnight": m.overnight, "overnight_effective": effective(m.overnight, 1),
        "marginal_cost": marginal,
        "nii_before": before["nii"], "nii_after": after["nii"], "nii_change": after["nii"] - before["nii"],
        # Only the change is reported. The level would look far too high, because the model leaves out
        # loan losses, required reserves and operating costs.
        "nim_change": after["nim"] - before["nim"],
        "ldr_before": before["loan_to_deposit"], "ldr_after": after["loan_to_deposit"],
        "liquidity_before": before["liquidity"], "liquidity_after": after["liquidity"],
    }


def curve(m: Market, bucket: str, elasticity: float) -> list[dict[str, float]]:
    steps = [i / 4 for i in range(-12, 13)]
    return [{"change": c, "nii_change": scenario(m, bucket, c, elasticity)["nii_change"]} for c in steps]


def repricing_gap(m: Market, shock: float = 1.0) -> dict:
    """Maturity mismatch: what a parallel move of market rates does to the next 12 months.

    A balance that reprices after d days earns the new rate for the remaining (365 - d) / 365 of the year.
    Demand deposits carry no rate here, so they do not reprice.
    """
    deposits = book(m)
    liquid = sum(deposits.values()) + m.bank.equity - sum(m.bank.loans.values())
    assets = [("Gecelik plasman", 1, liquid)] + [
        (name, m.bank.loan_repricing_days[k], m.bank.loans[k])
        for k, name in (("ticari", "Ticari kredi"), ("ihtiyac", "İhtiyaç kredisi"), ("konut", "Konut kredisi"))]
    debts = [(f"Mevduat, {LABELS[k]}", DAYS[k], deposits[k]) for k in DAYS]
    left = lambda d: max(0.0, 1 - d / 365)
    rows = [{"name": n, "days": d, "amount": a, "effect": a * shock / 100 * left(d)} for n, d, a in assets]
    rows += [{"name": n, "days": d, "amount": -a, "effect": -a * shock / 100 * left(d)} for n, d, a in debts]
    return {"rows": rows, "shock": shock, "total": sum(r["effect"] for r in rows)}
