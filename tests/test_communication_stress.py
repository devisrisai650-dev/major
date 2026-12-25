from experiments.communication_stress import compare

def test_partition():
    for row in compare("Partition",20,10):
        assert row["delivered"]==row["confirmed"]==0
        assert row["deadline_misses"]==20

def test_reproducible():
    assert compare("Severe",20,10,1)==compare("Severe",20,10,1)

def test_delivery_accounting():
    for row in compare("Extreme",50,12,2):
        assert 0<=row["confirmed"]<=row["delivered"]<=50
        assert row["deadline_misses"]+row["delivered"]==50
        assert row["transmissions"]<=50*12

def test_disabled_alternative_paths():
    rows=compare("Severe",30,12,3,False,False)
    assert len({(r["delivered"],r["confirmed"],r["transmissions"]) for r in rows})==1
