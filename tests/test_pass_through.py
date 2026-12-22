from datetime import date

import pytest

from mevduat import db
from mevduat.config import Series
from samples import RATE


def test_pass_through_finds_a_known_beta(tmp_path):
    """Deposit rate built as 0.8 x overnight, so the SQL must return beta 0.8 and r2 1."""
    con = db.connect(tmp_path / "t.db")
    fridays = [date.fromordinal(date(2026, 1, 2).toordinal() + 7 * i).isoformat() for i in range(30)]
    level = [40 + (i * 7 % 11) for i in range(30)]
    db.save(con, Series("TP.BISTTLREF.ORAN", "o", "overnight", None, 14), list(zip(fridays, level)), [], [])
    db.save(con, RATE, [(d, 0.8 * v) for d, v in zip(fridays, level)], [], [])
    row = db.query(con, "pass_through", since="2026-01-01")[0]
    assert row["weeks"] == 26
    assert row["beta"] == pytest.approx(0.8) and row["r2"] == pytest.approx(1)
