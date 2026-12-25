from datetime import datetime,timedelta,timezone
import numpy as np
import pytest
from floodai.historical_freshness import Observation
from floodai.energy_historical_rise import EnergyHistoricalRise
from floodai.historical_queued_rise import split_history

def make(budget,policy="receiver"):
    t=datetime(2025,1,1,tzinfo=timezone.utc)
    rows=[Observation("gauge","height",t+timedelta(minutes=15*i),
        t+timedelta(minutes=15*(i+1)),float(i),"m") for i in range(100)]
    train,_,scales,_=split_history(rows)
    return EnergyHistoricalRise(train,scales,seed=4,max_steps=5,
        conformal=False,energy_budget=budget,scheduler_policy=policy)

def good_channel(env):
    for obs in (env.obs,env.base.measurements):
        obs["snr_db"][:]=20.
        obs["available"][:]=True

def test_zero_budget_allows_only_wait():
    env=make(0)
    state=env.reset()
    assert env.mask().sum()==1 and env.mask()[env.wait]
    with pytest.raises(ValueError):env.step(0)
    for _ in range(5):
        new,_,_,info=env.step(env.wait)
        assert new.shape==state.shape and np.isfinite(new).all()
        assert info["energy_used"]==0 and info["useful_deliveries"]==0

def test_energy_charged_and_budget_reset():
    env=make(1.3)
    env.reset()
    good_channel(env)
    action=next(i for i,a in enumerate(env.actions) if a.mode=="OMA" and a.ris==0 and a.split==.8)
    assert env.mask()[action]
    cost=env.action_cost(action)
    _,_,_,info=env.step(action)
    assert info["energy_used"]==pytest.approx(cost)
    assert info["delivered"]
    assert info["useful_deliveries"]==1
    assert env.mask().sum()==1
    env.reset()
    assert env.remaining==pytest.approx(1.3)

@pytest.mark.parametrize("policy",["receiver","fifo","aoi"])
def test_policies_share_value_metric(policy):
    env=make(10,policy)
    env.reset()
    good_channel(env)
    action=next(i for i,a in enumerate(env.actions) if a.mode=="OMA" and a.ris==0 and a.split==.8)
    _,reward,_,info=env.step(action)
    assert np.isfinite(reward)
    assert info["incremental_value"]>0
    assert info["delivered_value"]==info["incremental_value"]
    assert info["energy_remaining"]>=0
