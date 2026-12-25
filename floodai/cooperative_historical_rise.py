"""Two-hop store-and-forward extension of the historical research environment.

Synthetic Markov relay links are independent of the direct RIS channel except
for shared scenario settings. A source retains a packet until destination
delivery or deadline. Relay decoding is not destination delivery. Perfect
feedback after each slot is assumed; no measured radio or energy claims.
"""
import math
import numpy as np
from floodai.energy_historical_rise import EnergyHistoricalRise

class CooperativeHistoricalRise(EnergyHistoricalRise):
    def __init__(self,*args,relay_enabled=True,**kwargs):
        super().__init__(*args,**kwargs)
        self.relay_enabled=bool(relay_enabled)
        self.upload=self.n_actions
        self.forward=self.n_actions+1
        self.n_actions+=2
        context=self.base.channel_context
        self.outage=float(context.get("node_outage_probability",0.))
        self.recovery=float(context.get("node_recovery_probability",.25))
        self.loss=min(.95,.05+max(0.,float(context.get("rain_mm") or 0.))*.005)
        if not all(math.isfinite(x) and 0<=x<=1 for x in (self.outage,self.recovery,self.loss)):
            raise ValueError("Invalid relay scenario")
        self.relay_rng=np.random.default_rng(np.random.SeedSequence([self.base.seed or 0,701]))
        self.relay_up=np.zeros(2,dtype=bool)
        self.relay_observed=np.zeros(2,dtype=bool)
        self.relay_uniform=np.ones(2)
        self.buffer=set()
        self.relay_uploads=self.relay_deliveries=self.relay_attempts=0

    def reset(self,priority=None):
        self.buffer.clear()
        self.relay_uploads=self.relay_deliveries=self.relay_attempts=0
        self.relay_up=self.relay_rng.random(2)>=self.outage
        self.relay_observed=self.relay_up.copy()
        self.relay_uniform=self.relay_rng.random(2)
        return super().reset(priority)

    def action_cost(self,action):
        if action in (self.upload,self.forward):
            return 1.25 if action==self.upload else 1.35
        return super().action_cost(action)

    def mask(self):
        mask=super().mask()
        p=self.packet
        if self.outage==1. and self.recovery==0.:
            mask[:]=False
            mask[self.wait]=True
            return mask
        if not self.relay_enabled or p is None:
            return mask
        buffered=p.packet_id in self.buffer
        if not buffered and p.deadline-self.clock>=2:
            mask[self.upload]=self.relay_observed[0] and self.remaining+1e-10>=self.action_cost(self.upload)+self.action_cost(self.forward)
        if buffered:
            mask[self.forward]=self.relay_observed[1] and self.remaining+1e-10>=self.action_cost(self.forward)
        return mask

    def state(self):
        p=self.packet
        buffered=bool(p is not None and p.packet_id in self.buffer)
        return np.concatenate([super().state(),[float(buffered),*self.relay_observed.astype(float),
            len(self.buffer)/self.scheduler.capacity,float(self.relay_enabled)]]).astype(np.float32)

    def transmit(self,action,truth):
        if action not in (self.upload,self.forward):
            return super().transmit(action,truth)
        self.relay_attempts+=1
        hop=0 if action==self.upload else 1
        success=bool(self.relay_up[hop] and self.relay_uniform[hop]>=self.loss)
        rates=np.zeros(2)
        if action==self.upload:
            if success:
                self.buffer.add(self.packet.packet_id)
                self.relay_uploads+=1
            return rates,False,"RELAY_UPLOAD"
        if success and self.packet.packet_id in self.buffer:
            rates[0]=self.required[0]
            self.relay_deliveries+=1
        return rates,False,"RELAY_FORWARD"

    def after_channel_advance(self):
        self.relay_observed=self.relay_up.copy()
        u=self.relay_rng.random(2)
        self.relay_up=np.where(self.relay_up,u>=self.outage,u<self.recovery)
        self.relay_uniform=self.relay_rng.random(2)

    def step(self,action):
        _,reward,done,info=super().step(action)
        # Buffers survive link outages but not packet expiration or delivery.
        self.buffer.intersection_update(self.scheduler.queue)
        info.update(relay_uploads=self.relay_uploads,relay_deliveries=self.relay_deliveries,
                    relay_attempts=self.relay_attempts,relay_buffered=len(self.buffer))
        return self.state(),reward,done,info
