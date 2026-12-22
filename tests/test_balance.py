import pytest

from conftest import BANK
from mevduat import db, load, pricing
from samples import TODAY

HEAD = "tarih,kalem,tutar_milyar_tl,yeniden_fiyatlanma_gun\n"
GOOD = HEAD + "2026-11-30,mevduat,100,\n2026-11-30,ozkaynak,10,\n2026-11-30,ticari,52,90\n2026-11-30,ihtiyac,18,365\n2026-11-30,konut,8,1825\n"


def test_balance_goes_from_file_to_calculation(tmp_path):
    (tmp_path / "b.csv").write_text(GOOD)
    con = db.connect(tmp_path / "t.db")
    assert load.load_balance(con, tmp_path / "b.csv", TODAY)
    assert pricing.bank_from_rows(db.query(con, "balance")) == BANK


@pytest.mark.parametrize("text", ["", HEAD, "a,b\n1,2\n", GOOD.replace(",100,", ",yüz,"), GOOD.replace(",52,", ",-52,"),
                                  GOOD.replace(",52,", ",nan,"), GOOD.replace("52,90", "52,"), GOOD.replace("2026-11-30,konut,8,1825\n", ""),
                                  GOOD.replace("konut", "ticari"), GOOD.replace("2026-11", "2027-11")])
def test_bad_balance_is_rejected_and_old_one_stays(tmp_path, text):
    con = db.connect(tmp_path / "t.db")
    for content, ok in ((GOOD, True), (text, False)):
        (tmp_path / "b.csv").write_text(content)
        assert load.load_balance(con, tmp_path / "b.csv", TODAY) is ok
    assert pricing.bank_from_rows(db.query(con, "balance")) == BANK
    status = db.query(con, "load_status")[0]
    assert status["status"] == "rejected" and status["last_ok"]
