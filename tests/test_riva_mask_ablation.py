from datetime import datetime,timedelta,timezone

import numpy as np
import pytest

from experiments.benchmark_riva_mask_ablation import MaskAblation,POLICIES
from experiments.benchmark_energy_rise import SCENARIOS
from floodai.historical_freshness import Observation
from floodai.riva_radio_environment import RivaRadioEnvironment
from floodai.riva_slot_policy import RivaSlotPolicy
from experiments.train_flood_rise import episode


def make(cls=MaskAblation,scenario="normal",**kwargs):
    t=datetime(2025,1,1,tzinfo=timezone.utc)
    rows=[Observation("gauge",v,t+timedelta(minutes=15*i),
        t+timedelta(minutes=15*i),float(i),u)
        for i in range(100) for v,u in (("height","m"),("flow","m3/s"))]
    return cls(rows,{("gauge","height","m"):100.,("gauge","flow","m3/s"):100.},
        seed=4,max_steps=20,energy_budget=20.,riva_ranking=True,
        single_link=True,link_calibration=True,channel_context=SCENARIOS[scenario],
        **kwargs)


def test_frozen_equivalence():
    a,b=make(RivaRadioEnvironment),make()
    assert episode(a,RivaSlotPolicy(a,lookahead=False),"HIGH")==episode(b,RivaSlotPolicy(b,lookahead=False),"HIGH")
    assert a.reconstruction_metrics()==b.reconstruction_metrics()


def test_coldstart_preserves_finite_margins():
    e=make(variant="coldstart_riva")
    e.reset("HIGH")
    cold=e.robust_rates()
    e.variant="raw_mask_riva"
    np.testing.assert_allclose(cold,e.robust_rates())
    for h in e.link_calibrator.samples:h.extend([2.]*12)
    e.variant="coldstart_riva"
    cold=e.robust_rates()
    e.variant="frozen_riva"
    np.testing.assert_allclose(cold,e.robust_rates())


@pytest.mark.parametrize("variant",POLICIES)
def test_partition(variant):
    e=make(scenario="partition",variant=variant)
    r=episode(e,RivaSlotPolicy(e,lookahead=False),"HIGH")
    assert r["delivered"]==r["energy_used"]==0
    assert r["wait"]==r["steps"]
