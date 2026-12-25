from datetime import datetime,timedelta,timezone

import numpy as np
import pytest
from experiments.benchmark_riva_final import FinalEnvironment
from experiments.benchmark_riva_mask_ablation import MaskAblation
from experiments.benchmark_energy_rise import SCENARIOS
from floodai.historical_freshness import Observation
from floodai.riva_policy import RivaPolicy
from floodai.riva_slot_policy import RivaSlotPolicy,forwarding_plan
from experiments.train_flood_rise import episode


def make(cls,**kwargs):
    t=datetime(2025,1,1,tzinfo=timezone.utc)
    rows=[Observation("gauge",v,t+timedelta(minutes=15*i),
        t+timedelta(minutes=15*i),float(i),u)
        for i in range(100) for v,u in (("height","m"),("flow","m3/s"))]
    return cls(rows,{("gauge","height","m"):100.,("gauge","flow","m3/s"):100.},
        seed=4,max_steps=20,energy_budget=20.,riva_ranking=True,
        single_link=True,link_calibration=True,channel_context=SCENARIOS["normal"],
        variant="coldstart_riva",**kwargs)


def test_candidate_equivalence():
    a,b=make(MaskAblation),make(FinalEnvironment)
    assert episode(a,RivaSlotPolicy(a,lookahead=False),"HIGH")==episode(b,RivaSlotPolicy(b,lookahead=False),"HIGH")
    assert a.reconstruction_metrics()==b.reconstruction_metrics()


def test_oma_mask():
    env=make(FinalEnvironment,oma_only=True)
    env.reset("HIGH")
    for mask in env._masks():
        assert all(not mask[i] for i,a in enumerate(env.actions) if a.mode!="OMA")
        assert mask[env.wait]
    row=episode(env,RivaSlotPolicy(env,lookahead=False),"HIGH")
    assert row["noma"]==row["rsma"]==0
    assert row["energy_used"]<=20+1e-9


def test_one_slot_closed_form():
    for p in (0.,.2,.7,1.):
        for u in (.1,.6,1.):
            plan=forwarding_plan([p],27,27,u,.025*.05)
            assert plan.value==pytest.approx(max(0.,p*u-.025*1.35))
            assert plan.attempts==int(p*u-.025*1.35>1e-12)
