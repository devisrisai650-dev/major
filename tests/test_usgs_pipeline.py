import json
from datetime import timedelta
import pytest
from floodai.historical_freshness import timestamp, HistoricalReplay
from experiments.usgs_continuous import connect, normalize, store
from experiments.usgs_replay import read_observations, impair

T = timestamp("2025-01-01T00:00:00Z")

def feature(approval="Approved"):
    return {"properties":{"parameter_code":"00065","unit_of_measure":"ft","value":"10",
            "time":T.isoformat(),"monitoring_location_id":"USGS-test",
            "time_series_id":"1","approval_status":approval}}

def test_normalization():
    r = normalize(feature(),T+timedelta(minutes=15))
    assert r[4] == pytest.approx(3.048)
    assert r[5] == "m"

def test_dedup_preserves_first_seen():
    db = connect(":memory:")
    store(db,[normalize(feature(),T)])
    store(db,[normalize(feature(),T+timedelta(hours=1))])
    assert db.execute("SELECT count(*) FROM observations").fetchone()[0] == 1
    first,last = db.execute("SELECT first_seen,last_seen FROM observations").fetchone()
    assert timestamp(first) == T
    assert timestamp(last) == T+timedelta(hours=1)

def test_quality_and_replay():
    db = connect(":memory:")
    store(db,[normalize(feature("Provisional"),T)])
    assert read_observations(db)[1] == 1
    rows,_ = read_observations(db,15,False)
    replay = HistoricalReplay(rows)
    assert replay.advance(T) == []
    assert len(replay.advance(T+timedelta(minutes=15))) == 1

def test_outages():
    db = connect(":memory:")
    store(db,[normalize(feature(),T)])
    rows,_ = read_observations(db)
    assert len(rows) == 1
    assert impair(rows,1) == []
    assert impair(rows,0) == rows
    assert impair(rows,0,outage_start=T,outage_end=T+timedelta(hours=1)) == []
