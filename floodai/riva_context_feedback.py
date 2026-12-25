"""Experimental RIVA contextual delivery feedback; frozen V3 remains unchanged.

Conditional empirical success probabilities, not a conformal guarantee.
Only completed selected-action outcomes update the estimator. The inherited
V3 channel mask still assumes full post-slot simulated CSI feedback.
"""
from collections import defaultdict, deque
import math
import numpy as np

from floodai.receiver_uncertainty import key
from floodai.riva_policy import bounded_loss
from floodai.riva_radio_environment import RivaRadioEnvironment
from floodai.riva_slot_policy import RivaSlotPolicy


class ContextFeedback:
    """Shrink selected-action context frequencies toward a mode/stream pool.

    Context = mode, single/dual resource allocation, stream, conservative
    rate slack bin. Fixed bins and pseudocounts are preregistered, not tuned
    on an external replay. Window counts are of attempted streams, not slots.
    """
    def __init__(self, window=128, strength=4.):
        if window<1 or not math.isfinite(strength) or strength<=0:
            raise ValueError("Invalid feedback configuration")
        self.window=window
        self.strength=strength
        self.pool=defaultdict(lambda:deque(maxlen=window))
        self.context=defaultdict(lambda:deque(maxlen=window))

    @staticmethod
    def feature(action, stream, rate, required):
        single=action.mode=="OMA" and action.split in (0.,1.)
        slack=(rate-required)/required
        # Three fixed rate-margin regimes, only for robust-eligible streams.
        band=0 if slack<.5 else 1 if slack<2. else 2
        return action.mode,stream,bool(single),band

    def mode_probability(self, feature):
        pool=self.pool.get(feature[:2],())
        return (1+sum(pool))/(2+len(pool))

    def probability(self, feature):
        prior=self.mode_probability(feature)
        history=self.context.get(feature,())
        return (sum(history)+self.strength*prior)/(len(history)+self.strength)

    def update(self,feature,success):
        self.pool[feature[:2]].append(int(bool(success)))
        self.context[feature].append(int(bool(success)))


class ResearchEnvironment(RivaRadioEnvironment):
    """Same physical model and masks; selectable utility and ACK observer."""
    def __init__(self,*args,utility_kind="riva",**kwargs):
        if utility_kind not in ("riva","aoi","voi"):
            raise ValueError("Unknown utility")
        self.utility_kind=utility_kind
        self.feedback=ContextFeedback()
        self.brier_context=self.brier_mode=0.
        self.feedback_checks=0
        super().__init__(*args,**kwargs)

    def reset(self,priority=None):
        # Match V3's per-episode direct-feedback lifecycle. No test training.
        self.feedback=ContextFeedback()
        self.brier_context=self.brier_mode=0.
        self.feedback_checks=0
        return super().reset(priority)

    def utility(self,p):
        if self.utility_kind=="riva":
            return super().utility(p)
        if p is None:return 0.
        row=self.payload[p.packet_id]
        k=key(row)
        old=self.receiver.get(k)
        target=self.reference.get(k)
        if target is None or (old is not None and row.observed_at<=old.observed_at):
            return 0.
        if self.utility_kind=="aoi":
            return 1. if old is None else min(1.,(row.observed_at-old.observed_at).total_seconds()/(60*self.freshness_minutes))
        before=bounded_loss(target.value,old.value if old else None,self.scales[k])
        after=bounded_loss(target.value,row.value,self.scales[k])
        return max(0.,before-after)

    def action_probability(self,i,stream,rate):
        feature=self.feedback.feature(self.actions[i],stream,rate,self.required[stream])
        return self.feedback.probability(feature)

    def step(self,action):
        # Capture context and predictions BEFORE super().step observes outcome.
        pending=[]
        if 0<=action<len(self.actions):
            rates=self.robust_rates()[action]
            for j,p in enumerate((self.packet,self.second)):
                if p is None or rates[j]<self.required[j]:continue
                feature=self.feedback.feature(self.actions[action],j,rates[j],self.required[j])
                pending.append((j,feature,self.feedback.probability(feature),
                                self.feedback.mode_probability(feature)))
        state,reward,done,info=super().step(action)
        secondary=bool(info["secondary_delivered"])
        successes=(info["delivered_count"]-int(secondary)>0,secondary)
        for j,feature,p,q in pending:
            y=int(successes[j])
            self.brier_context+=(p-y)**2
            self.brier_mode+=(q-y)**2
            self.feedback_checks+=1
            self.feedback.update(feature,y)
        return state,reward,done,info

    def reconstruction_metrics(self):
        out=super().reconstruction_metrics()
        out.update(feedback_checks=self.feedback_checks,brier_context_sum=self.brier_context,
                   brier_mode_sum=self.brier_mode)
        return out


class ContextRiva(RivaSlotPolicy):
    """Change direct probabilities only. Upload, forward, utility and mask fixed."""
    def act(self,state,mask,urgency=0.,epsilon=0.):
        e=self.env
        if not mask[e.wait]:raise ValueError("Wait must remain feasible")
        best=e.wait
        best_score=0.
        def consider(action,score):
            nonlocal best,best_score
            if score>best_score+1e-12:
                best,best_score=int(action),float(score)
            elif score>0 and abs(score-best_score)<=1e-12 and e.action_cost(action)<e.action_cost(best):
                best=int(action)
        valid=np.flatnonzero(mask[:len(e.actions)])
        if valid.size:
            rates=e.robust_rates()
            values=(e.utility(e.packet),e.utility(e.second))
            for i in valid:
                score=sum(e.action_probability(i,j,rates[i,j])*values[j]
                          for j in (0,1) if rates[i,j]>=e.required[j])-self.energy_price*e.action_cost(int(i))
                consider(i,score)
        if mask[e.forward]:
            consider(e.forward,self.forecast(1,1)[0]*e.utility(e.forward_packet)-self.energy_price*e.action_cost(e.forward))
        if mask[e.upload]:
            consider(e.upload,self.upload_index())
        return best
