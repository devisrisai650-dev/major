"""Historical observation arrivals + simulated radio; no operational flood assessment."""
from bisect import bisect_left,bisect_right
from datetime import timedelta
import math
import numpy as np
from floodai.queued_flood_rise import QueuedFloodRise
from floodai.flood_rise_environment import FloodRiseEnvironment
from floodai.semantic_scheduler import Packet, WEIGHTS, SemanticScheduler

class HistoricalQueuedRise(QueuedFloodRise):
    def __init__(self, rows, value_scales, *args, slot_minutes=15, **kwargs):
        super().__init__(*args,**kwargs)
        self.rows=sorted(rows,key=lambda r:r.available_at)
        self.times=[r.available_at for r in self.rows]
        self.scales=dict(value_scales)
        self.slot=timedelta(minutes=slot_minutes)
        if not self.rows or slot_minutes<=0 or any(not math.isfinite(v) or v<=0 for v in self.scales.values()):
            raise ValueError("Historical rows, positive slot and scales required")
        self.keys={(r.source,r.variable,r.unit) for r in self.rows}
        if not self.keys.issubset(self.scales):
            raise ValueError("Missing development value scales")
        self.start=None
        self.receiver={}
        self.payload={}
        self.index=0

    def reset(self, priority=None):
        span=self.times[-1]-self.times[0]-self.slot*self.base.max_steps
        slots=int(span//self.slot)
        if slots<0:
            raise ValueError("Historical partition too short for episode")
        self.start=self.times[0]+self.slot*int(self.traffic.integers(slots+1))
        self.index=bisect_left(self.times,self.start)
        self.receiver={}
        self.payload={}
        return super().reset(priority)

    def score(self,p):
        row=self.payload[p.packet_id]
        key=(row.source,row.variable,row.unit)
        old=self.receiver.get(key)
        if old is not None and row.observed_at<=old.observed_at:
            return 0.
        gain=1. if old is None else min(1.,(row.observed_at-old.observed_at)/ (self.slot*20))
        innovation=0. if old is None else min(1.,abs(row.value-old.value)/self.scales[key])
        # Persistence receiver: no claim that a forecast is a measurement.
        a,b,c=self.coefficients
        return WEIGHTS[p.priority]*(a*innovation+b*gain+c/max(1,p.deadline-self.clock))

    def prepare(self):
        self.scheduler.expire(self.clock)
        now=self.start+self.slot*self.clock
        end=bisect_right(self.times,now,lo=self.index)
        for row in self.rows[self.index:end]:
            key=(row.source,row.variable,row.unit)
            self.serial+=1
            self.payload[self.serial]=row
            generated=int((row.observed_at-self.start)//self.slot)
            # Uniform priority for gauge data, not a flood warning or risk class.
            self.scheduler.add(Packet(self.serial,repr(key),"HIGH",generated,
                                      self.clock+8,0.,.5),self.clock)
        self.index=end
        self.payload={i:r for i,r in self.payload.items() if i in self.scheduler.queue}
        self.packet=max(self.scheduler.queue.values(),key=lambda p:(self.score(p),-p.deadline,-p.packet_id),default=None)
        self.base.priority=self.packet.priority if self.packet else "LOW"
        self.required=np.array([.5,.5])

    def state(self):
        # Base reset may call state before prepare. Keep shape identical throughout.
        p=self.packet
        extra=[len(self.scheduler.queue)/self.scheduler.capacity,
               (p.deadline-self.clock)/16 if p else 0.,
               p.required_rate if p else 0.,
               self.score(p)/4 if p else 0.,
               min(1.,len(self.receiver)/max(1,len(self.keys)))]
        return np.concatenate([FloodRiseEnvironment.state(self),extra]).astype(np.float32)

    def on_receiver_update(self,row,now):
        """Hook for recording receiver knowledge at delivery before scheduling again."""

    def step(self,action):
        packet=self.packet
        expired=self.scheduler.expired
        _,reward,done,info=FloodRiseEnvironment.step(self,action)
        self.clock+=1
        delivered=bool(packet is not None and info["delivered"])
        if packet is None:
            reward=0.
        elif delivered:
            row=self.payload[packet.packet_id]
            key=(row.source,row.variable,row.unit)
            old=self.receiver.get(key)
            if self.scheduler.complete(packet.packet_id,self.clock):
                if old is None or row.observed_at>old.observed_at:
                    self.receiver[key]=row
                    self.on_receiver_update(row,self.start+self.slot*self.clock)
            else:
                delivered=False
        self.scheduler.expire(self.clock)
        reward-=2*(self.scheduler.expired-expired)
        if not done:
            dropped=self.scheduler.dropped
            self.prepare()
            reward-=self.scheduler.dropped-dropped
        else:
            self.packet=None
        info.update(self.scheduler.metrics())
        info["queue_delivered"]=info["delivered"]
        info["delivered"]=info["packet_delivered"]=delivered
        now=self.start+self.slot*self.clock
        ages=[(now-r.observed_at)/self.slot for r in self.receiver.values()]
        info["mean_aoi_slots"]=float(np.mean(ages)) if ages else None
        info["receiver_series_fraction"]=len(self.receiver)/len(self.keys)
        return self.state(),float(reward),done,info

def split_history(rows):
    """Split by availability; freeze normalization using earlier observations only."""
    times=sorted({r.available_at for r in rows})
    if len(times)<10:
        raise ValueError("Insufficient distinct availability times")
    cutoff=times[int(.8*len(times))]
    train=[r for r in rows if r.available_at<cutoff]
    test=[r for r in rows if r.available_at>=cutoff]
    groups={}
    for r in train:
        groups.setdefault((r.source,r.variable,r.unit),[]).append(r.value)
    scales={k:max(float(np.quantile(v,.9)-np.quantile(v,.1)),1e-9) for k,v in groups.items()}
    if any((r.source,r.variable,r.unit) not in scales for r in test):
        raise ValueError("Test contains unseen series; provide matched development data")
    return train,test,scales,cutoff


def external_history(development, evaluation):
    """Use explicitly separate data; freeze every scale on development only.
    For unseen stations transfer median within-series scale for matching variable
    and unit, never derive a scale from evaluation measurements.
    """
    if not development or not evaluation:
        raise ValueError("Both partitions must contain observations")
    key=lambda r:(r.source,r.variable,r.unit)
    groups={}
    last={}
    for r in development:
        k=key(r)
        groups.setdefault(k,[]).append(r.value)
        last[k]=max(last.get(k,r.observed_at),r.observed_at)
    scales={k:max(float(np.quantile(v,.9)-np.quantile(v,.1)),1e-9) for k,v in groups.items()}
    pooled={}
    for k,v in scales.items():
        pooled.setdefault(k[1:],[]).append(v)
    for r in evaluation:
        k=key(r)
        if k in last and r.observed_at<=last[k]:
            raise ValueError("External test must follow development for shared series")
        if k not in scales:
            if k[1:] not in pooled:
                raise ValueError("No development scale for evaluation variable/unit")
            scales[k]=float(np.median(pooled[k[1:]]))
    return development,evaluation,scales,None
