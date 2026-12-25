from datetime import datetime, timedelta, timezone
import pytest
from floodai.historical_freshness import Observation
from floodai.historical_queued_rise import external_history

T=datetime(2025,1,1,tzinfo=timezone.utc)
def series(source,start,unit="m",offset=0):
    return [Observation(source,"height",T+timedelta(hours=start+i),
        T+timedelta(hours=start+i),float(i+offset),unit) for i in range(20)]

def test_unseen_station_scale_uses_development_only():
    train=series("A",0)
    test=series("B",0,offset=100000)
    _,_,scales,_=external_history(train,test)
    assert scales["A","height","m"]==scales["B","height","m"]

def test_shared_station_cannot_overlap():
    with pytest.raises(ValueError):external_history(series("A",0),series("A",10))
    external_history(series("A",0),series("A",20))

def test_unknown_units_rejected():
    with pytest.raises(ValueError):external_history(series("A",0),series("B",0,unit="ft"))
