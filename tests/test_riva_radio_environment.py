from datetime import datetime,timedelta,timezone
import numpy as np
import pytest

from floodai.adaptive_access import AccessAction,evaluate,evaluate_many
from floodai.historical_freshness import Observation
from floodai.riva_radio_environment import AvailableLinkCalibration,RivaRadioEnvironment,RadioGreedy
from floodai.riva_slot_policy import RivaSlotPolicy
from experiments.train_flood_rise import episode


def sample(snr,available):
    return dict(snr_db=np.array(snr,dtype=float),available=np.array(available,dtype=bool))


def test_single_link_endpoints_and_legacy():
    obs=sample([[10.],[10.]],[[True],[False]])
    a=[AccessAction("OMA",0,0,1.),AccessAction("OMA",0,0,0.),
       AccessAction("OMA",0,0,.8),AccessAction("OMA",1,0,0.)]
    r=evaluate_many(obs,a)
    assert np.allclose(r,np.array([evaluate(obs,x) for x in a]))
    assert r[0,0]>0 and r[0,1]==0
    assert not r[1:3].any()
    assert r[3,1]>0 and r[3,0]==0


def test_calibration_no_outage_sentinel_and_no_future():
    cal=AvailableLinkCalibration(2)
    obs=sample([[10.,10.],[10.,10.]],[[True,True],[True,True]])
    truth=sample([[8.,9.],[-25.,-25.]],[[True,True],[False,False]])
    assert np.isinf(cal.radii()).all()
    for i in range(9):
        stats=cal.update(obs,truth)
        assert stats["observed_available_actual_unavailable_entries"]==2
    assert cal.radii()[0]==pytest.approx(2.)
    assert np.isinf(cal.radii()[1])
    lower=cal.lower(obs)
    assert np.allclose(lower["snr_db"][0],[8.,8.])
    assert not lower["available"][1].any()
    stats=cal.update(obs,truth)
    assert stats["finite_conditional_checks"]==1
    assert stats["finite_conditional_covered"]==1


def make(single=True,link=True,partition=False,budget=40.):
    t=datetime(2025,1,1,tzinfo=timezone.utc)
    rows=[Observation("gauge",v,t+timedelta(minutes=15*i),
        t+timedelta(minutes=15*i),float(i),u)
        for i in range(100) for v,u in (("height","m"),("flow","m3/s"))]
    env=RivaRadioEnvironment(rows,{("gauge","height","m"):100.,
        ("gauge","flow","m3/s"):100.},seed=4,max_steps=20,
        single_link=single,link_calibration=link,riva_ranking=True,
        energy_budget=budget,channel_context={"node_outage_probability":1.,
        "node_recovery_probability":0.} if partition else {})
    env.reset("HIGH")
    return env


def force_one(env):
    for obs in (env.obs,env.base.measurements):
        obs["snr_db"][:]=10.
        obs["available"][:]=False
        obs["available"][0,:]=True
    env.relay_observed[:]=False
    for _ in range(9):env.link_calibrator.update(env.obs,env.base.measurements)


def test_single_link_delivery_and_energy():
    env=make()
    force_one(env)
    assert not env.mask()[:env.legacy_direct_actions].any()
    a=RivaSlotPolicy(env).act(env.state(),env.mask())
    assert env.legacy_direct_actions<=a<len(env.actions)
    cost=env.action_cost(a)
    _,_,_,info=env.step(a)
    assert info["delivered_count"]==1
    assert info["energy_used"]==pytest.approx(cost)
    assert env.radio_stats["single_delivered"]==1


def test_legacy_action_count_and_partition():
    assert make(single=False,link=False).n_actions==219
    env=make(partition=True)
    force_one(env)
    assert env.mask().sum()==1 and env.mask()[env.wait]


def test_energy_mask():
    env=make(budget=0.)
    force_one(env)
    assert env.mask().sum()==1 and env.mask()[env.wait]


def test_matched_greedy_accounting():
    env=make()
    row=episode(env,RadioGreedy(env),"HIGH")
    assert row["arrivals"]==sum(row[k] for k in ("delivered","expired","dropped","pending"))
    assert 0<=row["energy_used"]<=40+1e-9
    assert env.radio_stats["single_delivered"]<=env.radio_stats["direct_delivered"]
    assert env.radio_stats["robust_direct_slots"]<=env.radio_stats["raw_direct_slots"]
