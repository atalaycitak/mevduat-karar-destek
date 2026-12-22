"""Keeps the data fresh while the API runs: no cron job or manual command is needed."""
import asyncio
import logging
from datetime import datetime, timedelta

from . import db, load

MAX_AGE = timedelta(hours=24)
CHECK_EVERY = timedelta(hours=6)
log = logging.getLogger("uvicorn.error")


def is_stale(status: list[dict], now: datetime) -> bool:
    """True if a source was never accepted or its last accepted load is older than MAX_AGE."""
    accepted = {r["code"]: r["last_ok"] for r in status}
    return any(not accepted.get(code) or now - datetime.fromisoformat(accepted[code]) > MAX_AGE
               for code in load.SOURCES)


def refresh_if_stale() -> bool:
    con = db.connect()
    try:
        stale = is_stale(db.query(con, "load_status"), datetime.now())
    finally:
        con.close()
    if stale:
        load.main()
    return stale


async def keep_fresh() -> None:
    while True:
        try:
            if await asyncio.to_thread(refresh_if_stale):
                log.info("Veri yenilendi, ayrıntılar load_log tablosunda")
        except Exception as e:      # the dashboard must keep working with the data it already has
            log.warning("Veri yenilenemedi: %s", e)
        await asyncio.sleep(CHECK_EVERY.total_seconds())
