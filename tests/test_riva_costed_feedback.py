from datetime import datetime,timedelta,timezone

import numpy as np
import pytest

from floodai.adaptive_access import AccessAction
from floodai.historical_freshness import Observation
from experiments.benchmark_energy_rise import SCENARIOS
from floodai.riva_costed_feedback import (active_entries,SelectedCalibration,
    CostedFeedbackEnvironment,FEEDBACK_POLICIES)
from floodai.riva_slot_policy import RivaSlotPolicy
from experiments.train_flood_rise import episode


def test_active_entries():
    assert active_entries(AccessAction("OMA",2,4,1.),3)==((2,4),)
    assert active_entries(AccessAction("OMA",2,4,0.),3)==((0,4),)
    assert active_entries(AccessAction("RSMA",2,4,.5),3)==((2,4),(0,4))


def test_unrequested_residuals_excluded():
    cal=SelectedCalibration(2)
    obs={"snr_db":np.array([[5.,100.],[100.,100.]]),
         "available":np.ones((2,2),dtype=bool)}
    truth={"snr_db":np.array([[4.,0.],[0.,0.]]),
           "available":np.ones((2,2),dtype=bool)}
    cal.requested=((0,0),)
    for _ in range(9):
        cal.update(obs,truth)
    assert cal.radii()[0]==1.
    assert np.isinf(cal.radii()[1])
    assert list(cal.samples[0])==[1.]*9
    cal.requested=()
    cal.update(obs,truth)
    assert len(cal.samples[0])==9
    cal.requested=((0,0),)
    truth["available"][0,0]=False
    cal.update(obs,truth)
    assert len(cal.samples[0])==9


def make(policy,scenario):
    t=datetime(2025,1,1,tzinfo=timezone.utc)
    rows=[Observation("gauge",v,t+timedelta(minutes=15*i),
        t+timedelta(minutes=15*i),float(i),u)
        for i in range(100) for v,u in (("height","m"),("flow","m3/s"))]
    return CostedFeedbackEnvironment(rows,{("gauge","height","m"):100.,
        ("gauge","flow","m3/s"):100.},seed=4,max_steps=20,
        energy_budget=20.,riva_ranking=True,single_link=True,
        channel_context=SCENARIOS[scenario],feedback_policy=policy,report_cost=.10)


def test_cost_includes_reports():
    env=make("all_selected","normal")
    env.reset("HIGH")
    direct=next(i for i in np.flatnonzero(env.mask()) if i<len(env.actions))
    n=len(env.report_plan(direct))
    assert n in (1,2)
    from floodai.riva_radio_environment import RivaRadioEnvironment
    assert env.action_cost(direct)==pytest.approx(
        RivaRadioEnvironment.action_cost(env,direct)+.10*n)
    before=env.remaining
    expected=env.action_cost(direct)
    env.step(direct)
    assert before-env.remaining==pytest.approx(expected)
    assert env.report_stats["reports_requested"]==n


@pytest.mark.parametrize("policy",FEEDBACK_POLICIES)
@pytest.mark.parametrize("scenario",["normal","partition"])
def test_feedback_episode(policy,scenario):
    env=make(policy,scenario)
    row=episode(env,RivaSlotPolicy(env,lookahead=False),"HIGH")
    m=env.reconstruction_metrics()
    assert row["arrivals"]==sum(row[k] for k in ("delivered","expired","dropped","pending"))
    assert 0<=row["energy_used"]<=20+1e-8
    assert 0<=m["report_energy"]<=row["energy_used"]+1e-8
    assert m["jointly_available_reports"]<=m["reports_requested"]<=2*m["report_slots"]
    assert m["report_slots"]<=sum(row[k] for k in ("oma","noma","rsma"))
    if policy=="no_report" or scenario=="partition":
        assert m["reports_requested"]==m["report_energy"]==0
        assert sum(m["final_calibration_counts"])==0
    if scenario=="partition":
        assert row["delivered"]==row["energy_used"]==0
        assert row["wait"]==row["steps"]
