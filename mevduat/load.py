"""Data pipeline: fetch -> validate -> store.  Run: python -m mevduat.load"""
import sys
from datetime import date

import httpx

from . import balance, db, evds, validate
from .config import BALANCE_CSV, SERIES, START

BALANCE = "BILANCO"                              # name of the internal source in load_log
SOURCES = [*(s.code for s in SERIES), BALANCE]


def load_balance(con, path, today: date) -> bool:
    try:
        rows = balance.read(path)
        errors, warnings = balance.check(rows, today)
    except (OSError, ValueError) as e:
        rows, errors, warnings = [], [f"bilanço dosyası: {e}"], []
    db.save_balance(con, BALANCE, rows, errors, warnings)
    report(BALANCE, len(rows), "Banka bilançosu (örnek)", errors, warnings)
    return not errors


def report(code: str, count: int, name: str, errors: list[str], warnings: list[str]) -> None:
    print(f"{'HATA' if errors else 'ok  '} {code:<20} {count:>4} satır  {name}")
    for m in errors + warnings:
        print("       -", m)


def main() -> int:
    con, today = db.connect(), date.today()
    failed = 0 if load_balance(con, BALANCE_CSV, today) else 1
    with httpx.Client(timeout=60) as client:
        for s in SERIES:
            try:
                rows = evds.fetch(s.code, date.fromisoformat(START), today, client)
                errors, warnings = validate.check(s, rows, today)
            except httpx.HTTPError as e:
                rows, errors, warnings = [], [f"{s.code}: servis hatası ({type(e).__name__})"], []
            db.save(con, s, rows, errors, warnings)
            failed += bool(errors)
            report(s.code, len(rows), s.name, errors, warnings)
    con.close()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
