"""Small client for the central bank's EVDS web service."""
from datetime import date, datetime

import httpx

from .config import EVDS_URL, api_key


def parse(payload: dict, code: str) -> list[tuple[str, float]]:
    """Turn an EVDS answer into (ISO date, value) rows. Empty observations are skipped."""
    field = code.replace(".", "_")
    rows = []
    for item in payload.get("items", []):
        raw = item.get(field)
        if raw in (None, ""):
            continue
        text = item["Tarih"]
        # Monthly series come as 2026-10, the others as 11-12-2026.
        fmt = "%Y-%m" if len(text) <= 7 else "%d-%m-%Y"
        rows.append((datetime.strptime(text, fmt).date().isoformat(), float(raw)))
    return rows


def fetch(code: str, start: date, end: date, client: httpx.Client) -> list[tuple[str, float]]:
    """Ask year by year, so a long daily series cannot hit the service's row limit."""
    rows: list[tuple[str, float]] = []
    for year in range(start.year, end.year + 1):
        a, b = max(start, date(year, 1, 1)), min(end, date(year, 12, 31))
        url = f"{EVDS_URL}/series={code}&startDate={a:%d-%m-%Y}&endDate={b:%d-%m-%Y}&type=json"
        answer = client.get(url, headers={"key": api_key()})
        answer.raise_for_status()
        # EVDS returns the whole week around the end date, so the first week of January comes back
        # in two answers. Drop exact copies only: two different values for one day must reach validation.
        seen = set(rows)
        rows += [r for r in parse(answer.json(), code) if r not in seen]
    return rows
