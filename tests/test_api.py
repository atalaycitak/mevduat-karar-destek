from fastapi.testclient import TestClient

from mevduat import api


def test_api_scenario_and_limits(monkeypatch, market):
    monkeypatch.setattr(api, "market", lambda: (market, []))
    client = TestClient(api.app)
    good = client.post("/api/scenario", json={"bucket": "3A", "change": 1, "elasticity": 2})
    assert good.status_code == 200 and len(good.json()["curve"]) == 25
    assert client.post("/api/scenario", json={"bucket": "3A", "change": 50}).status_code == 422
    assert client.post("/api/scenario", json={"bucket": "2A"}).status_code == 422


def test_api_says_what_to_do_when_there_is_no_data(monkeypatch):
    monkeypatch.setattr(api, "read", lambda name, **p: [])
    answer = TestClient(api.app).get("/api/market")
    assert answer.status_code == 503 and "mevduat.load" in answer.json()["detail"]
