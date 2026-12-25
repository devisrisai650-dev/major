import pytest
from types import SimpleNamespace
from floodai.riva_slot_policy import forwarding_plan,RivaSlotPolicy
from floodai.relay_continuation import relay_decision

def test_certain_forwarding_cost():
    r=forwarding_plan([1.,1.],4,2,1.,.1)
    assert r.value==pytest.approx(.8)
    assert r.attempts==1

def test_retry_expected_attempts():
    r=forwarding_plan([.5,.5],4,2,1.,0.)
    assert r.value==pytest.approx(.75)
    assert r.attempts==pytest.approx(1.5)

def test_budget_and_unavailable():
    assert forwarding_plan([1,1],1,2,1.,0.).attempts==0
    assert forwarding_plan([0,0],4,2,1.,0.).value==0

@pytest.mark.parametrize("budget",[0,2,4,6])
def test_value_matches_original_dp(budget):
    p=[.2,.7,.4]
    r=forwarding_plan(p,budget,2,1.,.025)
    old=relay_decision([0]*3,p,budget_ticks=budget,upload_ticks=1,
        forward_ticks=2,packet_value=1.,energy_price=.025,buffered=True)
    assert r.value==pytest.approx(old.value)

def test_upload_index_charges_both_slots():
    env=SimpleNamespace(upload_packet=SimpleNamespace(deadline=2),clock=0,
        base=SimpleNamespace(max_steps=2),remaining=10.,upload=1,forward=2,
        utility=lambda p:1.,action_cost=lambda a:1.25 if a==1 else 1.35)
    agent=RivaSlotPolicy(env,energy_price=0.)
    agent.forecast=lambda hop,horizon:[1.]*horizon
    assert agent.upload_index()==pytest.approx(.5)

def test_no_time_for_upload():
    env=SimpleNamespace(upload_packet=SimpleNamespace(deadline=1),clock=0,
        base=SimpleNamespace(max_steps=2),utility=lambda p:1.)
    assert RivaSlotPolicy(env).upload_index()==float("-inf")
