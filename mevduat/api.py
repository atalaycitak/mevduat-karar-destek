"""HTTP API and dashboard.  Run: uvicorn mevduat.api:app"""
import asyncio
import json
from contextlib import asynccontextmanager
from datetime import date, timedelta
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import commentary, db, pricing, refresh


@asynccontextmanager
async def lifespan(_):
    task = asyncio.create_task(refresh.keep_fresh())
    yield
    task.cancel()


app = FastAPI(title="Mevduat fiyatlama karar destek", lifespan=lifespan)
Bucket = Literal["1A", "3A", "6A", "1Y+"]


class ScenarioIn(BaseModel):
    bucket: Bucket = "3A"
    change: float = Field(1.0, ge=-3, le=3, description="Faiz değişikliği, puan")
    elasticity: float = Field(2.0, ge=0, le=30, description="1 puan artışın hacme etkisi, %")


class AuditIn(ScenarioIn):
    text: str = Field(max_length=2000)
    direction: Literal["artar", "azalir", "degismez"]


def read(name: str, **params) -> list[dict]:
    con = db.connect()
    try:
        return db.query(con, name, **params)
    finally:
        con.close()


def market() -> tuple[pricing.Market, list[dict]]:
    rows, balance = read("latest"), read("balance")
    if not balance or not any(r["kind"] == "overnight" for r in rows) or not any(r["kind"] == "deposit_rate" for r in rows):
        raise HTTPException(503, "Veri yok. Önce şunu çalıştır: python -m mevduat.load")
    return pricing.market_from_rows(rows, pricing.bank_from_rows(balance)), rows


def since(weeks: int) -> str:
    return (date.today() - timedelta(weeks=weeks)).isoformat()


@app.get("/api/market")
def get_market():
    m, rows = market()
    status = [{**r, "messages": json.loads(r["messages"])} for r in read("load_status")]
    return {"series": rows, "load": status, "bank": m.bank, "deposits": pricing.book(m), "gap": pricing.repricing_gap(m),
            "pass_through": read("pass_through", since=since(104)), "labels": pricing.LABELS}


@app.get("/api/history")
def get_history(bucket: Bucket = "3A", weeks: int = 104):
    return read("history", bucket=bucket, since=since(min(max(weeks, 4), 156)))


@app.post("/api/scenario")
def post_scenario(q: ScenarioIn):
    m, _ = market()
    return {"result": pricing.scenario(m, q.bucket, q.change, q.elasticity),
            "curve": pricing.curve(m, q.bucket, q.elasticity)}


def known(q: ScenarioIn) -> dict:
    m, _ = market()
    return commentary.facts(q.bucket, q.change, q.elasticity, pricing.scenario(m, q.bucket, q.change, q.elasticity))


@app.post("/api/commentary")
def post_commentary(q: ScenarioIn):
    return commentary.write(known(q))


@app.post("/api/audit")
def post_audit(q: AuditIn):
    return commentary.audit(q.text, q.direction, known(q))


@app.get("/")
def dashboard():
    return FileResponse(Path(__file__).parent / "static" / "index.html")
