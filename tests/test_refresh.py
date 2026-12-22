from datetime import datetime

from mevduat import load, refresh


def test_stale_when_missing_or_old():
    now = datetime(2026, 12, 23, 12)
    fresh = [{"code": c, "last_ok": "2026-12-23T01:00:00"} for c in load.SOURCES]
    assert not refresh.is_stale(fresh, now)
    assert refresh.is_stale([], now)
    assert refresh.is_stale(fresh[1:], now)
    assert refresh.is_stale([{**fresh[0], "last_ok": None}, *fresh[1:]], now)
    assert refresh.is_stale([{**fresh[0], "last_ok": "2026-12-22T01:00:00"}, *fresh[1:]], now)
