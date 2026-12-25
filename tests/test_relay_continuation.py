import pytest
from floodai.relay_continuation import relay_decision

def plan(u,f,**kwargs):
    defaults=dict(budget_ticks=3,upload_ticks=1,forward_ticks=2,packet_value=1.)
    defaults.update(kwargs)
    return relay_decision(u,f,**defaults)

def test_upload_has_future_destination_value():
    r=plan([1,0],[0,1])
    assert r.action=="UPLOAD" and r.value==1 and r.wait_value==0

def test_no_time_or_energy_for_two_hops():
    assert plan([1],[1]).action=="WAIT"
    assert plan([1,1],[1,1],budget_ticks=2).action=="WAIT"

def test_already_buffered_forward():
    r=plan([0],[.75],buffered=True,budget_ticks=2)
    assert r.action=="FORWARD" and r.value==pytest.approx(.75)

def test_wait_when_better_future_forecast():
    r=plan([.1,1,0],[0,0,1])
    assert r.action=="WAIT" and r.value==1

def test_energy_cost_of_failed_attempts():
    r=plan([.5,0],[0,1],energy_price=.1)
    assert r.action=="UPLOAD" and r.value==pytest.approx(.3)

def test_no_delivery_when_forward_unavailable():
    assert plan([1,1],[0,0]).action=="WAIT"

def test_invalid_probabilities():
    with pytest.raises(ValueError):
        plan([1.1],[1])
