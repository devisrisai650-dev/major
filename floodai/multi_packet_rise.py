"""V4 research simulator: two distinct logical payload streams per direct slot.

The scalar access model is unchanged; mapping two measurement series to its
streams is an abstraction, not a physical two-user deployment. A relay still
moves one payload per hop. All radio outcomes and energy costs are simulated.
"""
from bisect import bisect_right
from collections import Counter
from datetime import timedelta
import math
import numpy as np

from floodai.adaptive_access import evaluate, evaluate_many
from floodai.cooperative_historical_rise import CooperativeHistoricalRise
from floodai.receiver_uncertainty import key
from floodai.semantic_scheduler import Packet, WEIGHTS

WAIT_REASONS=("empty","partition","observed_link_or_rate","uncertainty_mask",
              "energy_budget","policy_wait")

class MultiPacketRise(CooperativeHistoricalRise):
    def __init__(self,*args,deadline_minutes=120.,freshness_minutes=300.,
                 dual_stream=True,**kwargs):
        super().__init__(*args,**kwargs)
        if not all(math.isfinite(v) and v>0 for v in (deadline_minutes,freshness_minutes)):
            raise ValueError("Positive physical time scales required")
        if deadline_minutes<self.slot.total_seconds()/60:
            raise ValueError("Deadline must be at least one communication slot")
        self.deadline_minutes=float(deadline_minutes)
        self.freshness_minutes=float(freshness_minutes)
        self.dual_stream=bool(dual_stream)
        self.second=self.upload_packet=self.forward_packet=None
        self.wait_reasons=Counter()
        self.diagnostic_slots=Counter()
        self.dual_delivered_slots=0
        self.delay_minutes=[]

    def reset(self,priority=None):
        self.second=self.upload_packet=self.forward_packet=None
        self.wait_reasons.clear()
        self.diagnostic_slots.clear()
        self.dual_delivered_slots=0
        self.delay_minutes=[]
        self.selected_age_minutes=[]
        return super().reset(priority)

    def receiver_score(self,p,uncertainty=True):
        row=self.payload[p.packet_id]
        k=key(row)
        old=self.receiver.get(k)
        if self.uncertainty_model is None:
            if old is not None and row.observed_at<=old.observed_at:
                return 0.
            gain=1. if old is None else min(1.,(row.observed_at-old.observed_at).total_seconds()/(60*self.freshness_minutes))
            innovation=0. if old is None else min(1.,abs(row.value-old.value)/self.scales[k])
            value=.5*gain+.5*innovation
        else:
            u=self.uncertainty_model.utility(row,old,self.received_at.get(k),
                self.start+self.slot*self.clock,self.scales[k],uncertainty=uncertainty,
                age_scale_seconds=60*self.freshness_minutes)
            if not u.eligible:return 0.
            value=u.score
        # Fixed wall-clock urgency scale, independent of communication slot size.
        remaining_minutes=(p.deadline-self.clock)*self.slot.total_seconds()/60
        return WEIGHTS[p.priority]*(.8*value+.2*min(1.,15./max(remaining_minutes,1e-9)))

    def score(self,p):
        if self.scheduler_policy=="fifo":return 1.
        if self.scheduler_policy=="aoi":
            row=self.payload[p.packet_id]
            old=self.receiver.get(key(row))
            if old is None:return 1.
            return max(0.,min(1.,(row.observed_at-old.observed_at).total_seconds()/(60*self.freshness_minutes)))
        return self.receiver_score(p,uncertainty=self.scheduler_policy!="receiver_no_uncertainty")

    def prepare(self):
        self.scheduler.expire(self.clock)
        now=self.start+self.slot*self.clock
        end=bisect_right(self.times,now,lo=self.index)
        for row in self.rows[self.index:end]:
            self.serial+=1
            self.payload[self.serial]=row
            generated=int((row.observed_at-self.start)//self.slot)
            deadline=int((row.available_at+timedelta(minutes=self.deadline_minutes)-self.start)//self.slot)
            self.scheduler.add(Packet(self.serial,repr(key(row)),"HIGH",generated,
                deadline,0.,.5),self.clock)
        self.index=end
        self.payload={i:r for i,r in self.payload.items() if i in self.scheduler.queue}
        self.buffer.intersection_update(self.scheduler.queue)
        ranked=sorted(self.scheduler.queue.values(),
                      key=lambda p:(self.score(p),-p.deadline,-p.packet_id),reverse=True)
        self.packet=ranked[0] if ranked else None
        self.second=next((p for p in ranked[1:] if p.source!=self.packet.source),None) if ranked and self.dual_stream else None
        self.upload_packet=next((p for p in ranked if p.packet_id not in self.buffer and p.deadline-self.clock>=2),None)
        self.forward_packet=next((p for p in ranked if p.packet_id in self.buffer),None)
        self.base.priority=self.packet.priority if self.packet else "LOW"
        self.required=np.array([.5,.5])

    def state(self):
        p=self.second
        f=self.forward_packet
        u=self.upload_packet
        slot_minutes=self.slot.total_seconds()/60
        # Existing feature positions retained; deadline scaled in wall-clock time.
        base=super().state()
        base[52]=(self.packet.deadline-self.clock)*slot_minutes/self.deadline_minutes if self.packet else 0.
        return np.concatenate([base,[
            float(p is not None),self.score(p)/4 if p else 0.,
            (p.deadline-self.clock)*slot_minutes/self.deadline_minutes if p else 0.,
            float(u is not None),self.score(u)/4 if u else 0.,
            float(f is not None),self.score(f)/4 if f else 0.,
            max(0.,1-self.clock/self.base.max_steps)]]).astype(np.float32)

    def _masks(self):
        raw=np.zeros(self.n_actions,dtype=bool)
        robust=raw.copy()
        affordable=raw.copy()
        raw[self.wait]=robust[self.wait]=affordable[self.wait]=True
        if self.packet is None or self.outage==1. and self.recovery==0.:
            return raw,robust,affordable
        def feasible(rates):
            eligible=rates[:,0]>=self.required[0]
            if self.second is not None:
                eligible|=rates[:,1]>=self.required[1]
            return eligible
        raw[:len(self.actions)]=feasible(evaluate_many(self.obs,self.actions))
        radius=self.calibrator.radius() if self.conformal else 0.
        if math.isfinite(radius):
            obs=dict(self.obs)
            obs["snr_db"]=self.obs["snr_db"]-radius
            robust[:len(self.actions)]=feasible(evaluate_many(obs,self.actions))
        if self.relay_enabled:
            raw[self.upload]=robust[self.upload]=bool(self.upload_packet and self.relay_observed[0])
            raw[self.forward]=robust[self.forward]=bool(self.forward_packet and self.relay_observed[1])
        affordable=robust.copy()
        for i in np.flatnonzero(robust):
            cost=self.action_cost(int(i))
            if i==self.upload:cost+=self.action_cost(self.forward)
            if cost>self.remaining+1e-10:affordable[i]=False
        return raw,robust,affordable

    def mask(self):
        return self._masks()[2]

    def expected_direct_count(self,rates):
        return int(rates[0]>=self.required[0])+int(self.second is not None and rates[1]>=self.required[1])

    def step(self,action):
        raw,robust,mask=self._masks()
        if not 0<=action<self.n_actions or not mask[action]:
            raise ValueError("Action is not feasible")
        if raw.sum()>1:self.diagnostic_slots["observed_feasible"]+=1
        if robust.sum()>1:self.diagnostic_slots["robust_feasible"]+=1
        if mask.sum()>1:self.diagnostic_slots["affordable_feasible"]+=1
        if self.second is not None:self.diagnostic_slots["two_payloads_available"]+=1
        if action==self.wait:
            reason=("empty" if self.packet is None else
                    "partition" if self.outage==1. and self.recovery==0. else
                    "observed_link_or_rate" if raw.sum()==1 else
                    "uncertainty_mask" if robust.sum()==1 else
                    "energy_budget" if mask.sum()==1 else "policy_wait")
            self.wait_reasons[reason]+=1

        cost=self.action_cost(action)
        mode="WAIT"
        successes=[]
        secondary=False
        truth=self.base.measurements
        if action in (self.upload,self.forward):
            self.relay_attempts+=1
            hop=0 if action==self.upload else 1
            success=bool(self.relay_up[hop] and self.relay_uniform[hop]>=self.loss)
            if action==self.upload:
                mode="RELAY_UPLOAD"
                if success:
                    self.buffer.add(self.upload_packet.packet_id)
                    self.relay_uploads+=1
            else:
                mode="RELAY_FORWARD"
                if success:
                    successes.append(self.forward_packet)
        elif action!=self.wait:
            a=self.actions[action]
            rates=evaluate(truth,a)
            mode=a.mode
            self.base.current_ris=a.ris
            if rates[0]>=self.required[0]:successes.append(self.packet)
            if self.second is not None and rates[1]>=self.required[1]:
                successes.append(self.second)
                secondary=True

        # Score and estimate against receiver state at the beginning of this slot.
        records=[]
        for p in successes:
            row=self.payload[p.packet_id]
            old=self.receiver.get(key(row))
            useful=old is None or row.observed_at>old.observed_at
            value=self.receiver_score(p)/4. if useful else 0.
            est=self.uncertainty_model.estimate(row,old,self.received_at.get(key(row))) if self.uncertainty_model else None
            records.append((p,row,useful,value,est))
        self.remaining=max(0.,self.remaining-cost)
        if self.conformal:
            self.calibrator.update(self.obs["snr_db"],truth["snr_db"],self.calibrator.radius())
        expired,dropped=self.scheduler.expired,self.scheduler.dropped
        self.clock+=1
        now=self.start+self.slot*self.clock
        count=0
        gained=0.
        for p,row,useful,value,est in records:
            if not self.scheduler.complete(p.packet_id,self.clock):continue
            count+=1
            self.delay_minutes.append((now-row.observed_at).total_seconds()/60)
            if mode=="RELAY_FORWARD":self.relay_deliveries+=1
            if useful:
                self.receiver[key(row)]=row
                self.on_receiver_update(row,now)
                self.useful_deliveries+=1
                gained+=value
                if est is not None and math.isfinite(est.upper-est.lower):
                    self.interval_evaluated+=1
                    self.interval_covered+=int(est.lower<=row.value<=est.upper)
        self.dual_delivered_slots+=int(count==2)
        self.delivered_value+=gained
        self.scheduler.expire(self.clock)
        self.buffer.intersection_update(self.scheduler.queue)
        self.base.step_count+=1
        self.base.simulator.advance()
        self.base.measurements=self.base.simulator.measure()
        self.base._history.append(self.base.measurements)
        self.obs=self.base.observe()
        self.after_channel_advance()
        done=self.base.step_count>=self.base.max_steps
        if not done:self.prepare()
        else:self.packet=self.second=self.upload_packet=self.forward_packet=None
        reward=gained-self.energy_weight*cost-.5*(self.scheduler.expired-expired)-.5*(self.scheduler.dropped-dropped)
        ages=[(now-r.observed_at).total_seconds()/60 for r in self.receiver.values()]
        info=dict(self.scheduler.metrics(),mode=mode,queue_delivered=self.scheduler.delivered,
            delivered=bool(count),packet_delivered=bool(count),delivered_count=count,
            secondary_delivered=secondary,coverage=self.calibrator.empirical_coverage,
            mean_aoi_slots=float(np.mean(ages))/(self.slot.total_seconds()/60) if ages else None,
            receiver_series_fraction=len(self.receiver)/len(self.keys),energy_cost=cost,
            energy_used=self.energy_budget-self.remaining,energy_remaining=self.remaining,
            useful_deliveries=self.useful_deliveries,delivered_value=self.delivered_value,
            incremental_value=gained,receiver_interval_evaluated=self.interval_evaluated,
            receiver_interval_covered=self.interval_covered,relay_attempts=self.relay_attempts,
            relay_uploads=self.relay_uploads,relay_deliveries=self.relay_deliveries,
            relay_buffered=len(self.buffer),simulation_only=True)
        return self.state(),float(reward),done,info
