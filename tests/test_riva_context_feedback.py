from datetime import datetime,timedelta,timezone
import pytest

from floodai.adaptive_access import AccessAction
from floodai.historical_freshness import Observation
from floodai.riva_context_feedback import ContextFeedback, ResearchEnvironment, ContextRiva
from floodai.riva_radio_environment import RivaRadioEnvironment
from floodai.riva_slot_policy import RivaSlotPolicy
from experiments.train_flood_rise import episode


def test_context_separation_and_shrinkage():
    model=ContextFeedback()
    single=model.feature(AccessAction("OMA",0,0,1.),0,.6,.5)
    dual=model.feature(AccessAction("OMA",0,0,.5),0,.6,.5)
    assert single!=dual
    assert model.probability(single)==.5
    for _ in range(8):
        model.update(single,True)
        model.update(dual,False)
    assert model.probability(single)>model.mode_probability(single)>model.probability(dual)
    assert model.mode_probability(single)==pytest.approx(.5)
    far=model.feature(AccessAction("OMA",0,0,1.),0,3.,.5)
    assert model.probability(far)==pytest.approx(.5)


def test_probability_bounds():
    model=ContextFeedback(window=3)
    f=("OMA",0,True,0)
    for outcome in [True]*10+[False]*10:
        model.update(f,outcome)
        assert 0<model.probability(f)<1
    assert len(model.context[f])==3 and len(model.pool[f[:2]])==3


def make(cls=ResearchEnvironment,partition=False,budget=20.):
    t=datetime(2025,1,1,tzinfo=timezone.utc)
    rows=[Observation("gauge",v,t+timedelta(minutes=15*i),
           t+timedelta(minutes=15*i),float(i),u)
          for i in range(100) for v,u in (("height","m"),("flow","m3/s"))]
    scales={("gauge","height","m"):100.,("gauge","flow","m3/s"):100.}
    return cls(rows,scales,seed=4,max_steps=20,energy_budget=budget,
        single_link=True,link_calibration=True,riva_ranking=True,
        channel_context={"node_outage_probability":1.,"node_recovery_probability":0.} if partition else {})


def test_instrumented_baseline_matches_frozen():
    a,b=make(RivaRadioEnvironment),make()
    x=episode(a,RivaSlotPolicy(a,lookahead=False),"HIGH")
    y=episode(b,RivaSlotPolicy(b,lookahead=False),"HIGH")
    assert x==y
    for k,v in a.reconstruction_metrics().items():
        assert v==b.reconstruction_metrics()[k]


@pytest.mark.parametrize("partition",[False,True])
def test_context_policy_accounting(partition):
    e=make(partition=partition)
    row=episode(e,ContextRiva(e,lookahead=False),"HIGH")
    m=e.reconstruction_metrics()
    assert row["arrivals"]==sum(row[k] for k in ("delivered","expired","dropped","pending"))
    assert 0<=row["energy_used"]<=20+1e-9
    assert 0<=m["brier_context_sum"]<=m["feedback_checks"]
    assert 0<=m["brier_mode_sum"]<=m["feedback_checks"]
    if partition:
        assert row["delivered"]==row["energy_used"]==m["feedback_checks"]==0
        assert m["reconstruction_missing"]==m["reconstruction_targets"]
