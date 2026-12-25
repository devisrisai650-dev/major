"""RIVA candidate: causal receiver-loss-aware multi-stream allocation.

The policy is a receding-horizon index heuristic, not an exact joint network
optimizer. Existing V4 channel masks, energy costs and rewards are unchanged.
"""
from collections import defaultdict
import math
import numpy as np

from floodai.adaptive_access import evaluate_many
from floodai.multi_packet_rise import MultiPacketRise
from floodai.receiver_uncertainty import key
from floodai.relay_continuation import relay_decision


def bounded_loss(target, estimate, scale):
    """Normalized absolute reconstruction loss; missing receiver value costs 1."""
    if not math.isfinite(scale) or scale<=0:
        raise ValueError("Positive finite development scale required")
    return 1. if estimate is None else min(1.,abs(target-estimate)/scale)


def relay_forecast(observed_up,outage,recovery,loss,horizon,*,initial=False):
    """Known-model Markov marginals from last observed link state.

    The initial slot observation is contemporaneous; later observations lag
    one slot. Future marginals do not condition on future ACKs or observations.
    """
    if horizon<0 or not all(math.isfinite(x) and 0<=x<=1 for x in (outage,recovery,loss)):
        raise ValueError("Invalid relay forecast")
    p=float(bool(observed_up))
    result=[]
    for t in range(horizon):
        if t or not initial:
            p=p*(1-outage)+(1-p)*recovery
        result.append(p*(1-loss))
    return result


class RivaEnvironment(MultiPacketRise):
    """Identical V4 physical model; optional RIVA candidate ranking.

    Reference observations are the latest source-available readings since
    episode start. Evaluation compares the receiver after each slot against
    the source snapshot at that slot's start, for every released series.
    """
    def __init__(self,*args,riva_ranking=False,error_aware=True,**kwargs):
        super().__init__(*args,**kwargs)
        self.riva_ranking=bool(riva_ranking)
        self.error_aware=bool(error_aware)
        self.reference={}
        self.direct_feedback=defaultdict(lambda:[1,1])
        self.loss_sum=0.
        self.loss_count=self.missing_count=0
        self.known_loss_sum=0.

    def reset(self,priority=None):
        self.reference.clear()
        self.direct_feedback.clear()
        self.loss_sum=self.known_loss_sum=0.
        self.loss_count=self.missing_count=0
        return super().reset(priority)

    def utility(self,p):
        if p is None:return 0.
        row=self.payload[p.packet_id]
        k=key(row)
        old=self.receiver.get(k)
        if old is not None and row.observed_at<=old.observed_at:return 0.
        target=self.reference.get(k)
        if target is None:return 0.
        gain=1. if old is None else min(1.,(row.observed_at-old.observed_at).total_seconds()/(60*self.freshness_minutes))
        if not self.error_aware:
            return .4+.6*gain
        before=bounded_loss(target.value,old.value if old else None,self.scales[k])
        after=bounded_loss(target.value,row.value,self.scales[k])
        return .2+.3*gain+.5*(before-after)

    def prepare(self):
        before=self.index
        super().prepare()
        for row in self.rows[before:self.index]:
            k=key(row)
            old=self.reference.get(k)
            if old is None or row.observed_at>old.observed_at:self.reference[k]=row
        if not self.riva_ranking:return
        ranked=sorted(self.scheduler.queue.values(),
            key=lambda p:(self.utility(p),-p.deadline,-p.packet_id),reverse=True)
        self.packet=ranked[0] if ranked else None
        self.second=next((p for p in ranked[1:] if p.source!=self.packet.source),None) if ranked and self.dual_stream else None
        self.upload_packet=next((p for p in ranked if p.packet_id not in self.buffer and p.deadline-self.clock>=2),None)
        self.forward_packet=next((p for p in ranked if p.packet_id in self.buffer),None)
        self.base.priority=self.packet.priority if self.packet else "LOW"

    def robust_rates(self):
        radius=self.calibrator.radius() if self.conformal else 0.
        if not math.isfinite(radius):
            return np.zeros((len(self.actions),2))
        obs=dict(self.obs)
        obs["snr_db"]=self.obs["snr_db"]-radius
        return evaluate_many(obs,self.actions)

    def direct_probability(self,mode,stream):
        # Beta(1,1) smoothed empirical frequency from earlier attempted
        # robust-eligible transmissions within this episode.
        yes,no=self.direct_feedback.get((mode,stream),(1,1))
        return yes/(yes+no)

    def step(self,action):
        refs=dict(self.reference)
        feedback=None
        if self.riva_ranking and 0<=action<len(self.actions):
            eligible=self.robust_rates()[action]>=self.required
            feedback=(self.actions[action].mode,bool(eligible[0]),bool(eligible[1] and self.second is not None))
        state,reward,done,info=super().step(action)
        if feedback is not None:
            mode,primary,secondary=feedback
            successes=(info["delivered_count"]-int(info["secondary_delivered"])>0,
                       bool(info["secondary_delivered"]))
            for stream,valid in enumerate((primary,secondary)):
                if valid:self.direct_feedback[mode,stream][0 if successes[stream] else 1]+=1
        for k,target in refs.items():
            old=self.receiver.get(k)
            loss=bounded_loss(target.value,old.value if old else None,self.scales[k])
            self.loss_count+=1
            self.loss_sum+=loss
            if old is None:self.missing_count+=1
            else:self.known_loss_sum+=loss
        return state,reward,done,info

    def reconstruction_metrics(self):
        return dict(reconstruction_loss_sum=self.loss_sum,
            reconstruction_targets=self.loss_count,
            reconstruction_missing=self.missing_count,
            reconstruction_known_loss_sum=self.known_loss_sum)


class RivaPolicy:
    """Compare expected immediate delivery gains and upload continuation gain.

    Future forwarding is a relaxed single-packet plan; other queue demands,
    channel correlation and future feasibility masks are not modeled by its DP.
    """
    TICK=.05

    def __init__(self,env,*,energy_price=.025,lookahead=True):
        if not math.isfinite(energy_price) or energy_price<0:
            raise ValueError("Nonnegative finite price required")
        self.env=env
        self.energy_price=float(energy_price)
        self.lookahead=bool(lookahead)

    def forecast(self,hop,horizon):
        e=self.env
        return relay_forecast(e.relay_observed[hop],e.outage,e.recovery,e.loss,
                              horizon,initial=e.clock==0)

    def upload_index(self):
        e=self.env
        p=e.upload_packet
        if p is None:return -math.inf
        horizon=min(p.deadline-e.clock,e.base.max_steps-e.clock)
        if horizon<2:return -math.inf
        value=e.utility(p)
        if value<=0:return -math.inf
        cu,cf=e.action_cost(e.upload),e.action_cost(e.forward)
        b=math.floor((e.remaining-cu+1e-10)/self.TICK)
        f=self.forecast(1,horizon)[1:]
        pu=self.forecast(0,1)[0]
        if self.lookahead:
            # Conditional on upload success, solve the remaining forwarding
            # problem. No credit for a failed first hop, no immediate delivery.
            future=relay_decision([0.]*len(f),f,budget_ticks=b,
                upload_ticks=round(cu/self.TICK),forward_ticks=round(cf/self.TICK),
                packet_value=value,energy_price=self.energy_price*self.TICK,buffered=True).value
        else:
            # Matched one-future-slot approximation (no retry planning).
            future=max(0.,f[0]*value-self.energy_price*cf)
        return pu*future-self.energy_price*cu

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
            probabilities={m:np.array([e.direct_probability(m,j) for j in (0,1)])
                           for m in ("OMA","NOMA","RSMA")}
            for i in valid:
                eligible=(rates[i]>=e.required).astype(float)
                score=float(np.dot(eligible*probabilities[e.actions[i].mode],values))-self.energy_price*e.action_cost(int(i))
                consider(i,score)
        if mask[e.forward]:
            consider(e.forward,self.forecast(1,1)[0]*e.utility(e.forward_packet)-self.energy_price*e.action_cost(e.forward))
        if mask[e.upload]:
            consider(e.upload,self.upload_index())
        return best
