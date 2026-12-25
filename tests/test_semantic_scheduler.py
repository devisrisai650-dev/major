from floodai.semantic_scheduler import Packet, SemanticScheduler


def packet(i, priority="HIGH", generated=0, deadline=5, source="gauge"):
    return Packet(i, source, priority, generated, deadline, 0.8)


def test_priority_selection():
    q = SemanticScheduler()
    q.add(packet(1, "LOW"), 0)
    q.add(packet(2, "CRITICAL"), 0)
    assert q.select(0).packet_id == 2


def test_deadline_selection():
    q = SemanticScheduler()
    q.add(packet(1, deadline=8), 0)
    q.add(packet(2, deadline=2), 0)
    assert q.select(1).packet_id == 2
    assert q.select(2).packet_id == 1
    assert q.expired == 1


def test_completion_at_deadline():
    q = SemanticScheduler()
    q.add(packet(1, deadline=2), 0)
    assert q.complete(1, 2)
    assert q.metrics()["mean_delay_slots"] == 2


def test_late_completion():
    q = SemanticScheduler()
    q.add(packet(1, deadline=2), 0)
    assert not q.complete(1, 3)
    assert q.expired == 1


def test_capacity_and_accounting():
    q = SemanticScheduler(capacity=1)
    assert q.add(packet(1), 0)
    assert not q.add(packet(2), 0)
    assert q.complete(1, 1)
    m = q.metrics()
    assert m["arrivals"] == sum(m[k] for k in ("delivered","expired","dropped","pending"))


def test_freshness_never_regresses():
    q = SemanticScheduler()
    q.add(packet(1, deadline=10), 0)
    q.add(packet(2, generated=2, deadline=10), 2)
    assert q.complete(2, 3)
    assert q.complete(1, 4)
    assert q.age("gauge", 4) == 2
