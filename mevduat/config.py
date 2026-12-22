"""Settings and the list of series we load. Codes and names were checked against EVDS."""
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("MEVDUAT_DB", ROOT / "mevduat.db"))
EVDS_URL = "https://evds3.tcmb.gov.tr/igmevdsms-dis"
BALANCE_CSV = Path(os.environ.get("MEVDUAT_BILANCO", ROOT / "data" / "ornek_bilanco.csv"))
START = "2024-01-01"


@dataclass(frozen=True)
class Series:
    code: str
    name: str
    kind: str          # deposit_rate | loan_rate | overnight | deposit_volume
    bucket: str | None  # maturity bucket or loan type
    max_gap_days: int  # longest acceptable distance between two observations


SERIES = [
    Series("TP.TRY.MT01", "1 aya kadar vadeli TL mevduat faizi", "deposit_rate", "1A", 14),
    Series("TP.TRY.MT02", "3 aya kadar vadeli TL mevduat faizi", "deposit_rate", "3A", 14),
    Series("TP.TRY.MT03", "6 aya kadar vadeli TL mevduat faizi", "deposit_rate", "6A", 14),
    Series("TP.TRY.MT05", "1 yıl ve daha uzun vadeli TL mevduat faizi", "deposit_rate", "1Y+", 14),
    Series("TP.KTF17", "Ticari kredi faizi (TL)", "loan_rate", "ticari", 14),
    Series("TP.KTF10", "İhtiyaç kredisi faizi (TL)", "loan_rate", "ihtiyac", 14),
    Series("TP.KTF12", "Konut kredisi faizi (TL)", "loan_rate", "konut", 14),
    Series("TP.BISTTLREF.ORAN", "TLREF gecelik referans faizi", "overnight", None, 14),
    Series("TP.KM.G02", "Sektör TL vadesiz mevduat", "deposit_volume", "vadesiz", 62),
    Series("TP.KM.G15", "Sektör TL 1 ay vadeli mevduat", "deposit_volume", "1A", 62),
    Series("TP.KM.G22", "Sektör TL 3 ay vadeli mevduat", "deposit_volume", "3A", 62),
    Series("TP.KM.G29", "Sektör TL 6 ay vadeli mevduat", "deposit_volume", "6A", 62),
    Series("TP.KM.G36", "Sektör TL 1 yıl ve daha uzun vadeli mevduat", "deposit_volume", "1Y+", 62),
]


def api_key() -> str:
    """Read the key from the environment, then from .env. The key never goes into a URL or a log."""
    key = os.environ.get("EVDS_API_KEY", "")
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("EVDS_API_KEY="):
                key = line.split("=", 1)[1].strip()
    if not key:
        raise RuntimeError("EVDS_API_KEY bulunamadı. .env.example dosyasını .env olarak kopyalayıp doldur.")
    return key
