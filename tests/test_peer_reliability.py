from floodai.peer_reliability import simulate, trace, benchmark

def test_partition():
    for r in benchmark("Partition",20):
        assert r["delivery"]==r["confirmed"]==0
        assert r["energy_per_confirmation"] is None

def test_relay_explicit_forward_and_reverse():
    # Initial direct/RIS probe fails; only relay links remain available.
    row=((False,False,True,True),(True,)*4,(True,)*4)
    r=simulate([row]*12,"adaptive",scenario="Normal")
    assert r["confirmed"] and r["application_deliveries"]==1
    hops=[e for e in r["events"] if e["path"]=="Relay"]
    assert [e["direction"] for e in hops]==["data","data","ack","ack"]
    assert r["energy"]<=12

def test_ack_loss_deduplicates():
    row=((True,)*4,(True,)*4,(False,)*4)
    r=simulate([row]*12,"direct")
    assert r["delivered"] and not r["confirmed"]
    assert r["application_deliveries"]==1 and r["attempts"]==6

def test_budget_and_reproducibility():
    assert benchmark("Severe",30,7)==benchmark("Severe",30,7)
    r=simulate(trace("Normal",12,7),"adaptive",budget=1)
    assert not r["confirmed"] and r["energy"]==0
