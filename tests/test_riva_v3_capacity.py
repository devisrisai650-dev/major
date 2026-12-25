from datetime import datetime,timedelta,timezone
from itertools import product

from experiments.audit_riva_v3_capacity import capacity,AuditEnvironment
from floodai.riva_radio_environment import RivaRadioEnvironment
from floodai.riva_slot_policy import RivaSlotPolicy
from floodai.historical_freshness import Observation
from experiments.train_flood_rise import episode


def test_budget_and_relay_order():
    assert capacity([([],True,False),([],False,True)],260,2)==1
    assert capacity([([],True,False),([],False,True)],259,2)==0
    assert capacity([([],False,True),([],True,False)],260,2)==0
    assert capacity([([(2,125)],False,False)],124,2)==0
    assert capacity([([(2,125)],False,False)],125,1)==1


def test_small_exhaustive_reference():
    trace=[([(1,125)],True,False), ([(2,140)],False,True), ([],False,True)]
    best=0
    for actions in product(range(5),repeat=len(trace)):
        b=n=c=0
        for (direct,u,f),a in zip(trace,actions):
            if a==0:continue
            if a in (1,2):
                choices=[cost for count,cost in direct if count>=a]
                if not choices:break
                n+=a;c+=min(choices)
            elif a==3 and u:b+=1;c+=125
            elif a==4 and f and b:b-=1;n+=1;c+=135
            else:break
        else:
            if c<=400 and n<=4:best=max(best,n)
    assert capacity(trace,400,4)==best


def make(cls,partition=False):
    t=datetime(2025,1,1,tzinfo=timezone.utc)
    rows=[Observation("gauge",v,t+timedelta(minutes=15*i),
        t+timedelta(minutes=15*i),float(i),u)
        for i in range(100) for v,u in (("height","m"),("flow","m3/s"))]
    return cls(rows,{("gauge","height","m"):100.,("gauge","flow","m3/s"):100.},
        seed=4,max_steps=20,energy_budget=20.,riva_ranking=True,
        single_link=True,link_calibration=True,
        channel_context={"node_outage_probability":1.,"node_recovery_probability":0.} if partition else {})


def test_observer_preserves_policy():
    a,b=make(AuditEnvironment),make(RivaRadioEnvironment)
    x=episode(a,RivaSlotPolicy(a,lookahead=False),"HIGH")
    y=episode(b,RivaSlotPolicy(b,lookahead=False),"HIGH")
    assert x==y
    c={k:capacity(t,2000,x["arrivals"]) for k,t in a.traces.items()}
    assert x["delivered"]<=c["robust"]<=c["observed"]<=c["truth"]


def test_partition_bound():
    e=make(AuditEnvironment,True)
    r=episode(e,RivaSlotPolicy(e,lookahead=False),"HIGH")
    assert r["delivered"]==0
    assert all(capacity(t,2000,r["arrivals"])==0 for t in e.traces.values())
