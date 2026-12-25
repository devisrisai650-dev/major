from datetime import datetime,timedelta,timezone
import numpy as np
import pytest

from floodai.historical_freshness import Observation
from floodai.multi_packet_rise import MultiPacketRise, WAIT_REASONS
from floodai.core_baselines import TabularQ
from experiments.benchmark_energy_rise import Reference

def make(slot=15,budget=40.,dual=True,conformal=False,partition=False):
    t=datetime(2025,1,1,tzinfo=timezone.utc)
    rows=[Observation("gauge",v,t+timedelta(minutes=15*i),
        t+timedelta(minutes=15*i),float(i),u)
        for i in range(100) for v,u in (("height","m"),("flow","m3/s"))]
    env=MultiPacketRise(rows,{("gauge","height","m"):100.,
        ("gauge","flow","m3/s"):100.},seed=4,max_steps=20,
        slot_minutes=slot,conformal=conformal,energy_budget=budget,
        dual_stream=dual,channel_context={"node_outage_probability":1.,
        "node_recovery_probability":0.} if partition else {})
    env.reset()
    while env.packet is None:env.step(env.wait)
    return env

def force(env,snr=20.):
    for obs in (env.obs,env.base.measurements):
        obs["snr_db"][:]=snr
        obs["available"][:]=True
    env.relay_up[:]=True
    env.relay_observed[:]=True
    env.relay_uniform[:]=1.

def direct(env):
    return next(i for i,a in enumerate(env.actions)
                if a.mode=="OMA" and a.ris==0 and a.split==.5)

def test_two_real_packets_delivered_in_one_slot():
    env=make()
    force(env)
    a,b=env.packet,env.second
    assert a.source!=b.source
    cost=env.action_cost(direct(env))
    state,_,_,info=env.step(direct(env))
    assert info["delivered_count"]==2 and info["secondary_delivered"]
    assert env.scheduler.delivered==2 and env.useful_deliveries==2
    assert len(env.receiver)==2 and env.dual_delivered_slots==1
    assert a.packet_id not in env.scheduler.queue and b.packet_id not in env.scheduler.queue
    assert info["energy_used"]==pytest.approx(cost)
    assert env.scheduler.arrivals==sum(env.scheduler.metrics()[k] for k in ("delivered","expired","dropped","pending"))
    assert state.shape==(70,) and np.isfinite(state).all()
    assert env.mask()[TabularQ(env.n_actions).act(state,env.mask())]

def test_single_stream_ablation():
    env=make(dual=False)
    force(env)
    assert env.second is None
    _,_,_,info=env.step(direct(env))
    assert info["delivered_count"]==1 and not info["secondary_delivered"]

def test_secondary_can_succeed_when_primary_does_not():
    env=make()
    force(env)
    a=env.actions[direct(env)]
    for obs in (env.obs,env.base.measurements):
        obs["snr_db"][a.channel,a.ris]=-3.
    primary,second=env.packet,env.second
    assert env.mask()[direct(env)]
    _,_,_,info=env.step(direct(env))
    assert info["delivered_count"]==1 and info["secondary_delivered"]
    assert primary.packet_id in env.scheduler.queue
    assert second.packet_id not in env.scheduler.queue

def test_relay_forward_uses_buffered_packet_not_primary():
    env=make()
    force(env)
    pid=env.second.packet_id
    env.buffer.add(pid)
    env.forward_packet=env.second
    assert env.packet.packet_id!=pid and env.mask()[env.forward]
    _,_,_,info=env.step(env.forward)
    assert info["delivered_count"]==1 and info["relay_deliveries"]==1
    assert pid not in env.buffer and pid not in env.scheduler.queue

def test_wait_diagnostics():
    env=make(budget=0.)
    force(env)
    env.step(env.wait)
    assert env.wait_reasons["energy_budget"]==1
    env=make(conformal=True)
    force(env)
    env.relay_observed[:]=False
    env.step(env.wait)
    assert env.wait_reasons["uncertainty_mask"]==1
    env=make(partition=True)
    env.step(env.wait)
    assert env.wait_reasons["partition"]==1
    env=make()
    force(env)
    env.step(env.wait)
    assert env.wait_reasons["policy_wait"]==1

def test_deadline_is_wall_clock_not_slot_count():
    for slot in (5,15):
        env=make(slot=slot)
        row=env.payload[env.packet.packet_id]
        end=env.start+env.packet.deadline*env.slot
        assert end<=row.available_at+timedelta(minutes=120)
        assert end>row.available_at+timedelta(minutes=120-slot)

def test_greedy_prefers_feasible_dual_delivery():
    env=make()
    force(env)
    a=Reference(env,"greedy").act(env.state(),env.mask())
    assert a<len(env.actions)
    _,_,_,info=env.step(a)
    assert info["delivered_count"]==2


def test_episode_diagnostics_and_accounting():
    from experiments.train_flood_rise import episode
    env=make()
    row=episode(env,Reference(env,"greedy"),"HIGH")
    assert row["arrivals"]==sum(row[k] for k in ("delivered","expired","dropped","pending"))
    assert row["delivered"]<=2*row["steps"]
    assert row["packets_per_slot"]==pytest.approx(row["delivered"]/row["steps"])
    assert sum(row["wait_"+k] for k in WAIT_REASONS)==row["wait"]
    assert 0<=row["slots_affordable_feasible"]<=row["slots_robust_feasible"]<=row["slots_observed_feasible"]<=row["steps"]
    assert 0<=row["energy_used"]<=env.energy_budget+1e-9
