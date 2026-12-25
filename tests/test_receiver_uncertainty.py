from datetime import datetime,timedelta,timezone
import math
import pytest
from floodai.historical_freshness import Observation
from floodai.receiver_uncertainty import ReceiverUncertainty,key
from floodai.energy_historical_rise import EnergyHistoricalRise

T=datetime(2025,1,1,tzinfo=timezone.utc)
def row(i,value=None):
    t=T+timedelta(minutes=15*i)
    return Observation("gauge","height",t,t+timedelta(minutes=15),
                       float(i if value is None else value),"m")

def test_development_calibration():
    model=ReceiverUncertainty.fit([row(i) for i in range(200)])
    old,target=row(100),row(104)
    e=model.estimate(target,old,old.available_at)
    assert e is not None and math.isfinite(e.upper)
    assert e.lower<=target.value<=e.upper
    assert e.issued_at<=e.target_at
    assert model.estimate(target,old,target.available_at) is None

def test_missing_calibration_is_not_false_certainty():
    model=ReceiverUncertainty.fit([row(0),row(1)])
    old,target=row(0),row(2)
    e=model.estimate(target,old,old.available_at)
    assert math.isinf(e.upper)
    u=model.utility(target,old,old.available_at,target.available_at,10.)
    assert u.eligible and u.uncertainty==0 and u.reason=="interval_unavailable"

def test_innovation_without_retroactive_forecast():
    model=ReceiverUncertainty.fit([row(i) for i in range(200)])
    old,target=row(1),row(3,10)
    u=model.utility(target,old,target.available_at,target.available_at,10.)
    assert u.innovation==pytest.approx(.9)
    assert u.uncertainty==0
    assert u.reason=="receiver_innovation_only"

def test_duplicate_and_future_data():
    model=ReceiverUncertainty.fit([row(i) for i in range(100)])
    old=row(5)
    assert not model.utility(old,old,old.available_at,old.available_at,10.).eligible
    with pytest.raises(ValueError):
        model.utility(row(6),old,old.available_at,old.available_at,10.)

def test_receiver_timestamp_updated_before_next_selection():
    rows=[row(i) for i in range(100)]
    model=ReceiverUncertainty.fit(rows)
    env=EnergyHistoricalRise(rows,{key(rows[0]):100.},seed=4,max_steps=5,
        conformal=False,energy_budget=10.,uncertainty_model=model)
    env.reset()
    for obs in (env.obs,env.base.measurements):
        obs["snr_db"][:]=20.
        obs["available"][:]=True
    action=next(i for i,a in enumerate(env.actions)
                if a.mode=="OMA" and a.ris==0 and a.split==.8)
    _,_,_,info=env.step(action)
    assert info["delivered"] and info["useful_deliveries"]==1
    assert env.received_at[key(rows[0])]==env.start+env.slot*env.clock
    assert env.interval_evaluated==0
