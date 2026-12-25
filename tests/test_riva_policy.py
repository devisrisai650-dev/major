from datetime import datetime,timedelta,timezone
from types import SimpleNamespace
import csv
import math
import numpy as np
import pytest

from floodai.historical_freshness import Observation
from floodai.riva_policy import RivaEnvironment,RivaPolicy,bounded_loss,relay_forecast
from experiments.benchmark_energy_rise import Reference
from experiments.benchmark_riva import run
from experiments.train_flood_rise import episode


def rows():
    t=datetime(2025,1,1,tzinfo=timezone.utc)
    return [Observation("gauge",v,t+timedelta(minutes=15*i),
        t+timedelta(minutes=15*i),float(i),u)
        for i in range(140) for v,u in (("height","m"),("flow","m3/s"))]


def make(ranking=True,budget=40.,partition=False):
    env=RivaEnvironment(rows(),{("gauge","height","m"):100.,
        ("gauge","flow","m3/s"):100.},seed=4,max_steps=20,
        conformal=False,energy_budget=budget,riva_ranking=ranking,
        channel_context={"node_outage_probability":1.,
        "node_recovery_probability":0.} if partition else {})
    env.reset()
    return env


def force(env,radio=True):
    for obs in (env.obs,env.base.measurements):
        obs["snr_db"][:]=20. if radio else -100.
        obs["available"][:]=radio
    env.relay_up[:]=True
    env.relay_observed[:]=True
    env.relay_uniform[:]=1.


def test_bounded_reconstruction_loss():
    assert bounded_loss(2,None,1)==1
    assert bounded_loss(2,2,1)==0
    assert bounded_loss(2,1.5,1)==.5
    assert bounded_loss(2,100,1)==1
    with pytest.raises(ValueError):bounded_loss(2,2,0)


def test_causal_markov_marginals():
    assert relay_forecast(True,.25,.2,.1,2,initial=True)==pytest.approx([.9,.675])
    assert relay_forecast(True,.25,.2,.1,2)==pytest.approx([.675,.55125])
    assert relay_forecast(False,1,0,.1,3)==[0,0,0]


def test_reference_contains_only_released_rows():
    env=make()
    for _ in range(3):
        now=env.start+env.slot*env.clock
        assert all(r.available_at<=now for r in env.reference.values())
        env.step(env.wait)
    m=env.reconstruction_metrics()
    assert m["reconstruction_targets"]==6
    assert m["reconstruction_missing"]==6
    assert m["reconstruction_loss_sum"]==6


def test_dual_delivery_and_causal_feedback():
    env=make()
    force(env)
    agent=RivaPolicy(env)
    a=agent.act(env.state(),env.mask())
    assert a<len(env.actions)
    mode=env.actions[a].mode
    assert env.direct_probability(mode,0)==.5
    _,_,_,info=env.step(a)
    assert info["delivered_count"]==2
    assert env.direct_probability(mode,0)==pytest.approx(2/3)
    assert env.direct_probability(mode,1)==pytest.approx(2/3)
    m=env.reconstruction_metrics()
    assert m["reconstruction_targets"]==2
    assert m["reconstruction_missing"]==0
    assert m["reconstruction_loss_sum"]==0


def test_relay_upload_then_forward():
    env=make()
    force(env,radio=False)
    env.relay_observed[1]=False
    agent=RivaPolicy(env,energy_price=0)
    a=agent.act(env.state(),env.mask())
    assert a==env.upload
    pid=env.upload_packet.packet_id
    _,_,_,info=env.step(a)
    assert info["delivered_count"]==0 and pid in env.buffer
    force(env,radio=False)
    env.relay_observed[0]=False
    assert agent.act(env.state(),env.mask())==env.forward
    _,_,_,info=env.step(env.forward)
    assert info["delivered_count"]==1 and pid not in env.buffer


def test_retry_planning_improves_continuation_value():
    env=make()
    force(env,radio=False)
    env.outage=.25
    env.recovery=.2
    env.loss=.2
    env.relay_observed[1]=False
    assert RivaPolicy(env,energy_price=0).upload_index()>RivaPolicy(env,energy_price=0,lookahead=False).upload_index()


@pytest.mark.parametrize("budget,partition",[(0.,False),(40.,True)])
def test_no_infeasible_action(budget,partition):
    env=make(budget=budget,partition=partition)
    force(env)
    assert RivaPolicy(env).act(env.state(),env.mask())==env.wait


def test_metrics_independent_of_policy_selection():
    a,b=make(),make(ranking=False)
    class Wait:
        def act(self,*args):return a.wait
    x=episode(a,Wait(),"HIGH")
    y=episode(b,Reference(b,"greedy"),"HIGH")
    m,n=a.reconstruction_metrics(),b.reconstruction_metrics()
    assert x["arrivals"]==y["arrivals"]
    assert m["reconstruction_targets"]==n["reconstruction_targets"]
    assert m["reconstruction_loss_sum"]==m["reconstruction_targets"]
    assert 0<=n["reconstruction_loss_sum"]<=n["reconstruction_targets"]


def test_benchmark_smoke_and_paired_metrics(tmp_path):
    source=tmp_path/"observations.csv"
    with source.open("w",newline="") as stream:
        writer=csv.writer(stream)
        writer.writerow(["source","variable","observed_at","available_at","value","unit"])
        for r in rows():writer.writerow([r.source,r.variable,r.observed_at.isoformat(),
            r.available_at.isoformat(),r.value,r.unit])
    result=run(SimpleNamespace(input=str(source),test_input=None,
        output=str(tmp_path/"result.json"),seeds=1,steps=8,eval_episodes=2,
        train_episodes=2,quantiles=3,batch_size=4,slot_minutes=15,
        deadline_minutes=120.,energy_budget=40.,energy_price=.025,
        scenarios=["normal","partition"],policies=["riva","riva_no_lookahead","greedy"]))
    assert len(result["results"])==12
    for r in result["results"]:
        assert r["arrivals"]==sum(r[k] for k in ("delivered","expired","dropped","pending"))
        assert 0<=r["energy_used"]<=40+1e-9
        assert 0<=r["reconstruction_loss_sum"]<=r["reconstruction_targets"]
        if r["scenario"]=="partition":
            assert r["delivered"]==0 and r["energy_used"]==0
            assert r["reconstruction_missing"]==r["reconstruction_targets"]
    assert all(r["ci95"] is None for r in result["paired_riva_differences"])
