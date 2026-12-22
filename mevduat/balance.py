"""Internal source: the bank's balance sheet, read from a CSV file.

The file in data/ is an example, not a real bank. It goes through the same path as the central bank
data (read -> check -> store -> log), so a real export could replace it without touching the calculation.
"""
import csv
from datetime import date
from pathlib import Path

LOANS = ("ticari", "ihtiyac", "konut")
ITEMS = ("mevduat", "ozkaynak", *LOANS)
COLUMNS = ["tarih", "kalem", "tutar_milyar_tl", "yeniden_fiyatlanma_gun"]
MAX_AGE_DAYS = 62


def read(path: Path) -> list[dict]:
    """CSV -> rows. Raises ValueError with a readable reason when the file cannot be understood."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"sütunlar {COLUMNS} olmalı, gelen {reader.fieldnames}")
        rows = []
        for r in reader:
            try:
                term = r["yeniden_fiyatlanma_gun"]
                rows.append({"day": date.fromisoformat(r["tarih"]).isoformat(), "item": r["kalem"],
                             "amount": float(r["tutar_milyar_tl"]), "reprice_days": int(term) if term else None})
            except (TypeError, ValueError) as e:
                raise ValueError(f"satır {reader.line_num} okunamadı ({e})") from e
    return rows


def check(rows: list[dict], today: date) -> tuple[list[str], list[str]]:
    """Return (errors, warnings), like validate.check. Any error keeps the whole file out."""
    errors, warnings = [], []
    for day in sorted({r["day"] for r in rows}):
        part = [r for r in rows if r["day"] == day]
        names = [r["item"] for r in part]
        if sorted(names) != sorted(ITEMS):
            errors.append(f"{day}: kalemler tam olarak {', '.join(ITEMS)} olmalı")
            continue
        amount = {r["item"]: r["amount"] for r in part}
        errors += [f"{day}: {k} tutarı pozitif olmalı" for k, v in amount.items() if not 0 < v < 1e6]
        errors += [f"{day}: {r['item']} için yeniden fiyatlanma günü eksik veya hatalı"
                   for r in part if r["item"] in LOANS and not (r["reprice_days"] or 0) > 0]
        if sum(amount[k] for k in LOANS) > amount["mevduat"] + amount["ozkaynak"]:
            warnings.append(f"{day}: krediler mevduat ve özkaynağı aşıyor, fark gecelik borçlanmayla kapanıyor")
    if not rows:
        return ["bilanço dosyası boş"], []
    last = max(r["day"] for r in rows)
    age = (today - date.fromisoformat(last)).days
    if age < 0:
        errors.append(f"{last}: tarih gelecekte")
    elif age > MAX_AGE_DAYS:
        warnings.append(f"bilanço {age} gün önceye ait")
    return errors, warnings
