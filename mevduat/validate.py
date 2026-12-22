"""Checks that run before anything is written to the database."""
from datetime import date

from .config import Series


def check(series: Series, rows: list[tuple[str, float]], today: date) -> tuple[list[str], list[str]]:
    """Return (errors, warnings). Any error keeps the whole series out of the database."""
    errors, warnings = [], []
    if not rows:
        return [f"{series.code}: hiç veri gelmedi"], []

    days = [d for d, _ in rows]
    if len(set(days)) != len(days):
        errors.append(f"{series.code}: aynı tarih birden fazla kez var")
    if days != sorted(days):
        errors.append(f"{series.code}: tarihler sıralı değil")

    is_rate = series.kind != "deposit_volume"
    for d, v in rows:
        if v <= 0 or (is_rate and v > 200):
            errors.append(f"{series.code}: {d} için beklenmeyen değer {v}")

    for (d0, v0), (d1, v1) in zip(rows, rows[1:]):
        gap = (date.fromisoformat(d1) - date.fromisoformat(d0)).days
        if gap > series.max_gap_days:
            warnings.append(f"{series.code}: {d0} ile {d1} arasında {gap} günlük boşluk")
        if is_rate and abs(v1 - v0) > 10:
            warnings.append(f"{series.code}: {d1} tarihinde {v1 - v0:+.2f} puanlık sıçrama")

    age = (today - date.fromisoformat(days[-1])).days
    if age > series.max_gap_days * 2:
        warnings.append(f"{series.code}: son veri {age} gün önceden")
    return errors, warnings
