"""SQLite access. Every query lives in mevduat/sql, written by hand."""
import json
import sqlite3
from datetime import datetime
from pathlib import Path

from .config import DB_PATH, Series

SQL = Path(__file__).parent / "sql"


def connect(path=DB_PATH) -> sqlite3.Connection:
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript((SQL / "schema.sql").read_text())
    return con


def query(con, name: str, **params) -> list[dict]:
    return [dict(r) for r in con.execute((SQL / f"{name}.sql").read_text(), params)]


def save(con, series: Series, rows, errors: list[str], warnings: list[str]) -> None:
    """Write one series and its log line in a single transaction. Rejected data is logged, not stored."""
    with con:
        con.execute(
            "INSERT INTO series VALUES (?, ?, ?, ?) ON CONFLICT(code) DO UPDATE SET name = excluded.name",
            (series.code, series.name, series.kind, series.bucket),
        )
        if not errors:
            con.executemany(
                "INSERT INTO observation VALUES (?, ?, ?) ON CONFLICT(code, day) DO UPDATE SET value = excluded.value",
                [(series.code, d, v) for d, v in rows],
            )
        _log(con, series.code, len(rows), errors, warnings)


def save_balance(con, code: str, rows: list[dict], errors: list[str], warnings: list[str]) -> None:
    """Same rule as save(): one transaction, and rejected data is logged but not stored."""
    with con:
        if not errors:
            con.executemany(
                "INSERT INTO balance VALUES (:day, :item, :amount, :reprice_days) ON CONFLICT(day, item) "
                "DO UPDATE SET amount = excluded.amount, reprice_days = excluded.reprice_days", rows)
        _log(con, code, len(rows), errors, warnings)


def _log(con, code: str, count: int, errors: list[str], warnings: list[str]) -> None:
    con.execute(
        "INSERT INTO load_log (run_at, code, rows, status, messages) VALUES (?, ?, ?, ?, ?)",
        (datetime.now().isoformat(timespec="seconds"), code, count,
         "rejected" if errors else "ok", json.dumps(errors + warnings, ensure_ascii=False)),
    )
