"""Historical hydrology with simulated radio and normalized incremental energy.
Costs are explicit assumptions, not measured joules. WAIT costs zero incremental
communication energy; standby/background energy is outside this model.
"""
import math
import numpy as np
from floodai.historical_queued_rise import HistoricalQueuedRise
from floodai.receiver_uncertainty import key

MODE_COST = {"OMA": 0.10, "NOMA": 0.18, "RSMA": 0.25}

class EnergyHistoricalRise(HistoricalQueuedRise):
    def __init__(self, *args, energy_budget=40., energy_weight=.15,
                 scheduler_policy="receiver", uncertainty_model=None, **kwargs):
        super().__init__(*args, **kwargs)
        if (not math.isfinite(energy_budget) or energy_budget < 0
                or not math.isfinite(energy_weight) or energy_weight < 0):
            raise ValueError("Invalid energy settings")
        if scheduler_policy not in ("receiver","fifo","aoi","receiver_no_uncertainty"):
            raise ValueError("Unknown scheduling policy")
        self.energy_budget=float(energy_budget)
        self.energy_weight=float(energy_weight)
        self.scheduler_policy=scheduler_policy
        self.uncertainty_model=uncertainty_model
        self.received_at={}
        self.interval_evaluated=self.interval_covered=0
        self.remaining=self.energy_budget
        self.useful_deliveries=0
        self.delivered_value=0.

    def reset(self, priority=None):
        self.received_at={}
        self.interval_evaluated=self.interval_covered=0
        self.remaining=self.energy_budget
        self.useful_deliveries=0
        self.delivered_value=0.
        return super().reset(priority)

    def score(self,p):
        if self.scheduler_policy=="fifo":
            # Earlier arrival ID wins ties in parent prepare().
            return 1.
        if self.scheduler_policy=="aoi":
            row=self.payload[p.packet_id]
            old=self.receiver.get((row.source,row.variable,row.unit))
            if old is not None and row.observed_at<=old.observed_at:
                return 0.
            return 1. if old is None else min(1.,(row.observed_at-old.observed_at)/(self.slot*20))
        return self.receiver_score(p,uncertainty=self.scheduler_policy!="receiver_no_uncertainty")

    def receiver_score(self,p,uncertainty=True):
        if self.uncertainty_model is None:
            return super().score(p)
        row=self.payload[p.packet_id]
        k=key(row)
        utility=self.uncertainty_model.utility(row,self.receiver.get(k),self.received_at.get(k),
            self.start+self.slot*self.clock,self.scales[k],uncertainty=uncertainty,
            age_scale_seconds=self.slot.total_seconds()*20)
        if not utility.eligible:
            return 0.
        from floodai.semantic_scheduler import WEIGHTS
        return WEIGHTS[p.priority]*(.8*utility.score+.2/max(1,p.deadline-self.clock))

    def action_cost(self,action):
        if action==self.wait:
            return 0.
        a=self.actions[action]
        return 1.0 + 0.15 + MODE_COST[a.mode] + .1*(a.ris!=self.base.current_ris)

    def mask(self):
        mask=super().mask()
        for i in np.flatnonzero(mask):
            if self.action_cost(int(i))>self.remaining+1e-10:
                mask[i]=False
        mask[self.wait]=True
        return mask

    def state(self):
        return np.concatenate([super().state(),
            [self.remaining/max(self.energy_budget,1e-12)]]).astype(np.float32)

    def on_receiver_update(self,row,now):
        self.received_at[key(row)]=now

    def step(self,action):
        if not 0<=action<self.n_actions or not self.mask()[action]:
            raise ValueError("Action exceeds feasibility or energy budget")
        cost=self.action_cost(action)
        p=self.packet
        value=0.
        useful=False
        estimate=None
        row=None
        if p is not None:
            row=self.payload[p.packet_id]
            old=self.receiver.get((row.source,row.variable,row.unit))
            useful=old is None or row.observed_at>old.observed_at
            # Identical receiver-value metric for every scheduling policy.
            value=self.receiver_score(p)/4.
            if self.uncertainty_model is not None:
                estimate=self.uncertainty_model.estimate(row,old,self.received_at.get(key(row)))
        expired,dropped=self.scheduler.expired,self.scheduler.dropped
        _,_,done,info=super().step(action)
        self.remaining=max(0.,self.remaining-cost)
        if useful and info["delivered"]:
            if estimate is not None and math.isfinite(estimate.upper-estimate.lower):
                self.interval_evaluated+=1
                self.interval_covered+=int(estimate.lower<=row.value<=estimate.upper)
        gained=value if useful and info["delivered"] else 0.
        self.useful_deliveries+=int(useful and info["delivered"])
        self.delivered_value+=gained
        reward=(gained-self.energy_weight*cost
                - .5*(self.scheduler.expired-expired)
                - .5*(self.scheduler.dropped-dropped))
        info.update(energy_cost=cost,energy_used=self.energy_budget-self.remaining,
            energy_remaining=self.remaining,useful_deliveries=self.useful_deliveries,
            delivered_value=self.delivered_value,incremental_value=gained,
            receiver_interval_evaluated=self.interval_evaluated,receiver_interval_covered=self.interval_covered)
        return self.state(),float(reward),done,info
