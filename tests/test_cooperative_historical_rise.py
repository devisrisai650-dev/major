from datetime import datetime,timedelta,timezone
import numpy as np
import pytest
from floodai.historical_freshness import Observation
from floodai.cooperative_historical_rise import CooperativeHistoricalRise
from floodai.core_baselines import TabularQ,DoubleDQN

def make(budget=20,relay_enabled=True,partition=False):
    t=datetime(2025,1,1,tzinfo=timezone.utc)
    # Exactly one series; repeated observations keep the same packet selectable
    # by holding a long enough historical slot between arrivals.
    rows=[Observation("gauge","height",t+timedelta(hours=i),
        t+timedelta(hours=i),float(i),"m") for i in range(30)]
    env=CooperativeHistoricalRise(rows,{("gauge","height","m"):30.},
        seed=4,max_steps=12,slot_minutes=15,conformal=False,energy_budget=budget,
        relay_enabled=relay_enabled,
        channel_context={"node_outage_probability":1.,"node_recovery_probability":0.} if partition else {})
    env.reset()
    # Align the next controlled trial with a packet arrival.
    while env.packet is None and env.clock<4:
        env.step(env.wait)
    assert env.packet is not None
    return env

def force(env,up):
    env.relay_up[:]=up
    env.relay_observed[:]=True
    env.relay_uniform[:]=1.

def test_two_hop_delivery_and_outage_recovery():
    env=make()
    pid=env.packet.packet_id
    force(env,True)
    assert env.mask()[env.upload] and not env.mask()[env.forward]
    _,_,_,info=env.step(env.upload)
    assert not info["delivered"] and pid in env.buffer
    assert info["relay_uploads"]==1
    force(env,False)
    assert env.packet.packet_id==pid
    _,_,_,info=env.step(env.forward)
    assert not info["delivered"] and pid in env.buffer
    force(env,True)
    assert env.packet.packet_id==pid
    _,_,_,info=env.step(env.forward)
    assert info["delivered"] and info["relay_deliveries"]==1 and pid not in env.buffer
    assert info["energy_used"]==pytest.approx(1.25+2*1.35)
    assert info["useful_deliveries"]==1

def test_no_relay_and_energy_mask():
    env=make(budget=2.)
    assert not env.mask()[env.upload]
    env=make(relay_enabled=False)
    assert not env.mask()[env.upload] and not env.mask()[env.forward]

def test_partition_wait_only():
    env=make(partition=True)
    while env.clock<env.base.max_steps:
        assert np.flatnonzero(env.mask()).tolist()==[env.wait]
        _,_,_,info=env.step(env.wait)
        assert not info["delivered"] and info["energy_used"]==0

def test_expired_relay_buffer_removed():
    env=make()
    pid=env.packet.packet_id
    force(env,True)
    env.step(env.upload)
    while pid in env.scheduler.queue and env.clock<env.base.max_steps:
        env.step(env.wait)
    if pid not in env.scheduler.queue:
        assert pid not in env.buffer

def test_learning_references():
    env=make()
    s=env.state()
    m=env.mask()
    for agent in (TabularQ(env.n_actions),DoubleDQN(len(s),env.n_actions)):
        action=agent.act(s,m)
        assert m[action]
        agent.remember(s,action,1.,s,True,m)
        loss=agent.train_step(1)
        assert loss is None or np.isfinite(loss)
