from datetime import timedelta
import math
import pytest
from floodai.historical_freshness import timestamp
from floodai.freshness_forecaster import FreshnessForecaster

T=timestamp("2025-01-01T00:00:00Z")

def test_damped_trend():
    f=FreshnessForecaster(tau_seconds=60)
    f.observe(T,1,T,T)
    t=T+timedelta(minutes=1)
    f.observe(t,2,t,t)
    e=f.predict(t,t+timedelta(minutes=10))
    assert 2<e.value<3
    assert e.last_observed_at==t
    assert e.provenance=="estimated"
    assert math.isinf(e.upper)

def test_future_observation_rejected():
    f=FreshnessForecaster()
    with pytest.raises(ValueError):
        f.observe(T,1,T+timedelta(minutes=1),T)

def test_calibration():
    f=FreshnessForecaster("persistence")
    f.observe(T,1,T,T)
    for i in range(1,21):
        t=T+timedelta(minutes=i)
        e=f.predict(T,t)
        f.calibrate(e,t,2,t,t)
    e=f.predict(T,T+timedelta(hours=1))
    assert e.lower==0 and e.upper==2

def test_no_history():
    assert FreshnessForecaster().predict(T,T) is None
