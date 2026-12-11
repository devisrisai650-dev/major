"""RIVA research UI integration: exercise the real frozen environment."""
import csv
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from services import riva_lab as lab


@pytest.fixture
def client(monkeypatch,tmp_path):
    monkeypatch.setattr(lab,"ROOT",tmp_path)
    p=tmp_path/lab.DATASETS["reference"]
    p.parent.mkdir(parents=True)
    t=datetime(2025,1,1,tzinfo=timezone.utc)
    with p.open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f)
        w.writerow(["source","variable","observed_at","available_at","value","unit"])
        for i in range(140):
            d=t+timedelta(minutes=15*i)
            for v,u in (("height","m"),("flow","m3/s")):
                w.writerow(["gauge",v,d.isoformat(),d.isoformat(),float(i),u])
    app=FastAPI()
    app.include_router(lab.router)
    app.dependency_overrides[lab.require_user]=lambda: {"id":1,"role":"user"}
    with TestClient(app) as c:
        yield c


def test_options_and_missing_report(client):
    r=client.get("/api/riva/options")
    assert r.status_code==200
    assert r.json()["datasets"]=={"reference":True,"external":False}
    assert client.get("/api/riva/benchmarks/external20").status_code==404
    assert client.get("/api/riva/benchmarks/unknown").status_code==404


def test_authentication_required():
    app=FastAPI()
    app.include_router(lab.router)
    with TestClient(app) as c:
        assert c.get("/api/riva/options").status_code==401
        assert c.post("/api/riva/run",json={}).status_code==401
        assert c.get("/api/riva/benchmarks/reference40").status_code==401
        assert c.get("/riva-lab",follow_redirects=False).status_code==303


def test_replay_partition(client):
    r=client.post("/api/riva/run",json={"scenario":"partition","budget":10})
    assert r.status_code==200,r.text
    result=r.json()
    assert result["simulation_only"] is True
    assert len(result["trace"])==20
    assert result["summary"]["delivered"]==0
    assert result["summary"]["energy_used"]==0
    assert all(s["action_kind"]=="wait" for s in result["trace"])


@pytest.mark.parametrize("policy",lab.POLICIES)
def test_replay_budget_and_packet_accounting(client,policy):
    r=client.post("/api/riva/run",json={"scenario":"normal","policy":policy,"budget":20})
    assert r.status_code==200,r.text
    result=r.json()
    assert result["policy"]==policy
    trace=result["trace"]
    assert [s["slot"] for s in trace]==list(range(1,21))
    for s in trace:
        assert -1e-8<=s["energy_remaining"]<=s["energy_before"]+1e-8<=20+2e-8
        assert s["energy_before"]-s["energy_remaining"]==pytest.approx(s["energy_cost"])
        assert s["arrivals"]==s["total_delivered"]+s["expired"]+s["dropped"]+s["pending"]
        assert s["affordable_actions"]<=s["robust_actions"]<=s["raw_actions"]
    summary=result["summary"]
    assert summary["delivered"]==sum(s["delivered"] for s in trace)
    assert summary["energy_used"]==pytest.approx(sum(s["energy_cost"] for s in trace))


def test_missing_data_and_invalid_request(client):
    assert client.post("/api/riva/run",json={"dataset":"external"}).status_code==503
    assert client.post("/api/riva/run",json={"budget":999}).status_code==422
    assert client.post("/api/riva/run",json={"warmup_episodes":99}).status_code==422
