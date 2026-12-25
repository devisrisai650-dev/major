"""Simulation-only queued FLOOD-RISE environment."""
import numpy as np
from floodai.flood_rise_environment import FloodRiseEnvironment
from floodai.semantic_scheduler import Packet, SemanticScheduler, WEIGHTS


class QueuedFloodRise(FloodRiseEnvironment):
    def __init__(self, *args, arrival_rate=1.2, coefficients=(.4,.3,.3), **kwargs):
        super().__init__(*args, **kwargs)
        self.arrival_rate = float(arrival_rate)
        self.coefficients = np.asarray(coefficients, dtype=float)
        if (not np.isfinite(self.arrival_rate) or self.arrival_rate < 0
                or self.coefficients.shape != (3,)
                or not np.isfinite(self.coefficients).all()
                or (self.coefficients < 0).any()
                or not np.isclose(self.coefficients.sum(), 1)):
            raise ValueError("Invalid traffic or urgency configuration")
        self.traffic = np.random.default_rng(self.base.seed)
        self.scheduler = SemanticScheduler()
        self.packet = None
        self.clock = 0
        self.serial = 0

    def score(self, p):
        a,b,c = self.coefficients
        age = min(1, self.scheduler.age(p.source,self.clock)/self.scheduler.max_age)
        return WEIGHTS[p.priority]*(a*p.semantic+b*age+c/max(1,p.deadline-self.clock))

    def prepare(self):
        self.scheduler.expire(self.clock)
        for _ in range(self.traffic.poisson(self.arrival_rate)):
            j = int(self.traffic.integers(4))
            priority = tuple(WEIGHTS)[j]
            deadline = (16,12,8,4)[j]
            self.serial += 1
            self.scheduler.add(Packet(self.serial, priority, priority, self.clock,
                                      self.clock+deadline, float(self.traffic.uniform(.3,1)),
                                      (.25,.4,.5,.75)[j]), self.clock)
        self.packet = max(self.scheduler.queue.values(),
                          key=lambda p:(self.score(p),-p.deadline,-p.packet_id), default=None)
        self.base.priority = self.packet.priority if self.packet else "LOW"
        self.required = np.array([self.packet.required_rate if self.packet else .5,.5])

    def reset(self, priority=None):
        self.scheduler = SemanticScheduler()
        self.clock = self.serial = 0
        self.packet = None
        super().reset(priority)
        self.prepare()
        return self.state()

    @property
    def urgency(self):
        return self.score(self.packet)/4 if self.packet else 0.0

    def state(self):
        p = self.packet
        extra = [len(self.scheduler.queue)/self.scheduler.capacity,
                 (p.deadline-self.clock)/16 if p else 0,
                 p.required_rate if p else 0,
                 p.semantic if p else 0,
                 min(1,self.scheduler.age(p.source,self.clock)/20) if p else 0]
        return np.concatenate([super().state(),extra]).astype(np.float32)

    def mask(self):
        mask = super().mask()
        if self.packet is None:
            mask[:] = False
            mask[self.wait] = True
        return mask

    def step(self, action):
        packet = self.packet
        expired_before = self.scheduler.expired
        _, reward, done, info = super().step(action)
        self.clock += 1
        if packet is None:
            reward = 0.0
        elif info["delivered"]:
            self.scheduler.complete(packet.packet_id,self.clock)
        self.scheduler.expire(self.clock)
        reward -= 2.0*(self.scheduler.expired-expired_before)
        if not done:
            dropped_before = self.scheduler.dropped
            self.prepare()
            reward -= self.scheduler.dropped-dropped_before
        else:
            self.packet = None
        delivered = bool(packet is not None and info["delivered"])
        info.update(self.scheduler.metrics())
        info["queue_delivered"] = info["delivered"]
        info["delivered"] = delivered
        info["packet_delivered"] = delivered
        info["mean_aoi_slots"] = float(np.mean([
            self.scheduler.age(s,self.clock) for s in self.scheduler.latest
        ])) if self.scheduler.latest else None
        return self.state(),float(reward),done,info
