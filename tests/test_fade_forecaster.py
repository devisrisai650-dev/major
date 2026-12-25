from datetime import datetime, timedelta, timezone
import math
import pytest
from floodai.fade_forecaster import FADE
from floodai.historical_freshness import Observation
from experiments.benchmark_forecasting import benchmark

T=datetime(2025,1,1,tzinfo=timezone.utc)

def initialized():
    f=FADE(min_feedback=2)
    f.observe(T,1,T,T)
    t=T+timedelta(minutes=15)
    f.observe(t,2,t,t)
    return f,t

@pytest.mark.parametrize("favor_trend",[True,False])
def test_learns_from_available_feedback(favor_trend):
    f,now=initialized()
    for i in range(2):
        target=now+timedelta(minutes=15)
        e=f.predict(now,target)
        assert e.damped_weight==0
        truth=e.damped if favor_trend else e.persistence
        f.calibrate(e,target,truth,target,target)
        now=target
    e=f.predict(now,now+timedelta(minutes=15))
    assert e.damped_weight==pytest.approx(float(favor_trend))
    assert e.last_observed_at==T+timedelta(minutes=15)
    assert e.provenance=="estimated"

def test_no_future_feedback_or_clock_reversal():
    f,now=initialized()
    t=now+timedelta(minutes=15)
    e=f.predict(now,t)
    with pytest.raises(ValueError):
        f.calibrate(e,t,3,t,now)
    assert f.stats[-1][2]==0
    assert math.isinf(e.upper)
    with pytest.raises(ValueError):
        f.predict(T,t)

def test_empty_history():
    assert FADE().predict(T,T) is None

def test_paired_benchmark():
    rows=[]
    for i in range(100):
        t=T+timedelta(minutes=15*i)
        rows.append(Observation("test","gauge_height",t,t+timedelta(minutes=15),
                                float(i%10),"m"))
    result=benchmark(rows,missing=.25,seed=42,horizon_minutes=60)
    assert {r["method"] for r in result}=={"persistence","linear","damped","fade"}
    assert all(r["targets"]==r["predictions"]==20 for r in result)
    baseline=benchmark(rows,missing=.25,seed=42,horizon_minutes=60,methods=("persistence",))
    assert baseline==[r for r in result if r["method"]=="persistence"]
