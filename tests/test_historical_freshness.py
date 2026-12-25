from datetime import timedelta
import pytest
from floodai.historical_freshness import Observation, HistoricalReplay, timestamp, load_csv

T = timestamp("2020-01-01T00:00:00Z")

def row(minutes=0, delay=0, value=1):
    t = T+timedelta(minutes=minutes)
    return Observation("gauge","stage",t,t+timedelta(minutes=delay),value,"m")

def test_no_future_leakage():
    r = HistoricalReplay([row(0,30)])
    r.advance(T)
    assert r.snapshot("gauge","stage","m")["status"] == "MISSING"
    r.advance(T+timedelta(minutes=30))
    s = r.snapshot("gauge","stage","m")
    assert s["age_seconds"] == 1800
    assert s["freshness"] == pytest.approx(0.60653066)
    assert s["simulation_only"]

def test_stale():
    r = HistoricalReplay([row()])
    r.advance(T+timedelta(hours=3))
    assert r.snapshot("gauge","stage","m")["status"] == "STALE"

def test_late_old_record_does_not_replace_new():
    r = HistoricalReplay([row(0,60,1),row(20,0,2)])
    r.advance(T+timedelta(hours=1))
    assert r.snapshot("gauge","stage","m")["value"] == 2

def test_clock_and_timezone():
    r = HistoricalReplay([])
    r.advance(T)
    with pytest.raises(ValueError):
        r.advance(T-timedelta(seconds=1))
    with pytest.raises(ValueError):
        timestamp("2020-01-01T00:00:00")

def test_csv(tmp_path):
    p = tmp_path/"data.csv"
    p.write_text("source,variable,observed_at,available_at,value,unit\ngauge,stage,2020-01-01T00:00:00Z,2020-01-01T00:30:00Z,2.5,m\n")
    assert load_csv(p)[0].value == 2.5
