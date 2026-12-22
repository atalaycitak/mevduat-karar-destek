from datetime import date

from mevduat import evds, validate
from samples import RATE, TODAY


def test_parse_reads_weekly_and_monthly_dates_and_skips_empty_values():
    weekly = {"items": [{"Tarih": "11-12-2026", "TP_X": "44.04"}, {"Tarih": "18-12-2026", "TP_X": None}]}
    assert evds.parse(weekly, "TP.X") == [("2026-12-11", 44.04)]
    assert evds.parse({"items": [{"Tarih": "2026-10", "TP_X": "5"}]}, "TP.X") == [("2026-10-01", 5.0)]


class FakeClient:
    """Both years return the first week of January, as EVDS does."""
    def __init__(self, second_value):
        self.answers = [[("27-12-2024", "59"), ("03-01-2025", "56")], [("03-01-2025", second_value), ("10-01-2025", "55")]]

    def get(self, url, headers):
        items = [{"Tarih": d, "TP_X": v} for d, v in self.answers.pop(0)]
        return type("R", (), {"raise_for_status": lambda s: None, "json": lambda s: {"items": items}})()


def test_year_boundary_copy_is_dropped_but_conflict_is_rejected(monkeypatch):
    monkeypatch.setenv("EVDS_API_KEY", "test")
    span = date(2024, 12, 20), date(2025, 1, 10)
    same = evds.fetch("TP.X", *span, FakeClient("56"))
    assert [d for d, _ in same] == ["2024-12-27", "2025-01-03", "2025-01-10"]
    conflict = evds.fetch("TP.X", *span, FakeClient("57"))
    assert validate.check(RATE, conflict, TODAY)[0]
