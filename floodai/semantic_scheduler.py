"""Simulation-only deadline-aware semantic scheduling."""
from dataclasses import dataclass
import math

WEIGHTS = {"LOW": 1.0, "MEDIUM": 1.5, "HIGH": 2.5, "CRITICAL": 4.0}


@dataclass(frozen=True)
class Packet:
    packet_id: int
    source: str
    priority: str
    generated: int
    deadline: int
    semantic: float
    required_rate: float = 0.5

    def __post_init__(self):
        if (self.priority not in WEIGHTS or self.deadline <= self.generated
                or not 0 <= self.semantic <= 1
                or not math.isfinite(self.required_rate) or self.required_rate <= 0):
            raise ValueError("Invalid packet parameters")


class SemanticScheduler:
    def __init__(self, max_age=20, capacity=128):
        if max_age <= 0 or capacity <= 0:
            raise ValueError("Positive age and capacity required")
        self.max_age = max_age
        self.capacity = capacity
        self.queue = {}
        self.latest = {}
        self.arrivals = self.delivered = self.expired = self.dropped = 0
        self.delays = []

    def expire(self, now):
        expired = [key for key, p in self.queue.items() if p.deadline <= now]
        for key in expired:
            del self.queue[key]
        self.expired += len(expired)

    def add(self, packet, now):
        if packet.generated > now or packet.packet_id in self.queue:
            raise ValueError("Future or duplicate packet")
        self.expire(now)
        self.arrivals += 1
        self.latest.setdefault(packet.source, packet.generated)
        if packet.deadline <= now:
            self.expired += 1
            return False
        if len(self.queue) >= self.capacity:
            self.dropped += 1
            return False
        self.queue[packet.packet_id] = packet
        return True

    def age(self, source, now):
        return max(0, now-self.latest.get(source, now))

    def urgency(self, packet, now):
        freshness = min(1.0, self.age(packet.source, now)/self.max_age)
        remaining = max(1, packet.deadline-now)
        return WEIGHTS[packet.priority]*(0.4*packet.semantic
                + 0.3*freshness + 0.3/remaining)

    def select(self, now):
        self.expire(now)
        return max(self.queue.values(), key=lambda p: (
            self.urgency(p, now), -p.deadline, -p.packet_id), default=None)

    def complete(self, packet_id, now):
        packet = self.queue.get(packet_id)
        if packet is None:
            return False
        if now > packet.deadline:
            self.expire(now)
            return False
        del self.queue[packet_id]
        self.delivered += 1
        self.delays.append(now-packet.generated)
        self.latest[packet.source] = max(self.latest[packet.source], packet.generated)
        return True

    def metrics(self):
        return {"arrivals": self.arrivals, "delivered": self.delivered,
                "expired": self.expired, "dropped": self.dropped,
                "pending": len(self.queue),
                "delivery_ratio": self.delivered/max(1,self.arrivals),
                "mean_delay_slots": sum(self.delays)/len(self.delays) if self.delays else None}
