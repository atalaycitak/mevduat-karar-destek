from mevduat import db
from samples import RATE


def test_rejected_series_is_logged_but_not_stored(tmp_path):
    con = db.connect(tmp_path / "t.db")
    db.save(con, RATE, [("2026-12-11", -1.0)], ["hata"], [])
    assert con.execute("SELECT COUNT(*) FROM observation").fetchone()[0] == 0
    assert con.execute("SELECT status FROM load_log").fetchone()[0] == "rejected"
