from datetime import datetime,timedelta,timezone
from itertools import product
from floodai.historical_freshness import Observation
from floodai.multi_packet_rise import MultiPacketRise
from experiments.audit_channel_capacity import collect,relaxed_capacity
from experiments.benchmark_energy_rise import SCENARIOS


def brute(trace):
    maximum=0
    for actions in product(range(3),repeat=len(trace)):
        b=n=0
        for (d,u,f),a in zip(trace,actions):
            if a==0:n+=d
            elif a==1 and u:b+=1
            elif a==2 and f and b:b-=1;n+=1
        maximum=max(maximum,n)
    return maximum


def test_two_hops_in_order():
    assert relaxed_capacity([(0,True,False),(0,False,True)])==1
    assert relaxed_capacity([(0,False,True),(0,True,False)])==0
    assert relaxed_capacity([(0,True,True)])==0


def test_shared_slot_competition():
    assert relaxed_capacity([(2,True,False),(2,False,True)])==4
    assert relaxed_capacity([(0,True,False),(2,False,True),(0,False,True)])==3


def test_dynamic_program_matches_exhaustive_search():
    trace=[(1,True,False),(0,True,True),(2,False,True),(0,False,True)]
    assert relaxed_capacity(trace)==brute(trace)


def make(scenario,budget=40.):
    t=datetime(2025,1,1,tzinfo=timezone.utc)
    rows=[Observation("gauge",v,t+timedelta(minutes=15*i),
        t+timedelta(minutes=15*i),float(i),u)
        for i in range(80) for v,u in (("height","m"),("flow","m3/s"))]
    return MultiPacketRise(rows,{("gauge","height","m"):100.,
        ("gauge","flow","m3/s"):100.},seed=10000,max_steps=20,
        channel_context=SCENARIOS[scenario],energy_budget=budget)


def test_partition_has_zero_capacity():
    r=collect(make("partition"))
    assert r["capacity"]=={"truth":0,"observed":0,"robust":0}
    assert r["steps"]==20 and r["arrivals"]==40


def test_nested_bounds_and_energy():
    r=collect(make("normal",budget=2.5))
    c=r["capacity"]
    assert 0<=c["robust"]<=c["observed"]<=c["truth"]<=4
    assert c["truth"]<=r["arrivals"]
    assert r["counts"]["infinite_radius_slots"]>0
