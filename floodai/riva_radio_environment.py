"""Opt-in RIVA V3 radio extensions, with unchanged legacy V4/V2 defaults.

Per-channel lower SNR calibration is conditional on observed and actual
availability. Outage risk is NOT covered by these intervals. Full matrix
feedback remains a simulator assumption and is only used after the action.
"""
from collections import deque, Counter
import math
import numpy as np

from floodai.adaptive_access import AccessAction, evaluate_many
from floodai.riva_policy import RivaEnvironment


class AvailableLinkCalibration:
    """One residual per channel per slot (max over jointly available RIS).

    Fixed finite-sample empirical quantile; no conditional coverage guarantee
    under temporal dependence or selection. Samples persist across episodes
    like the existing V4 matrix calibrator, and start empty for each seed.
    """
    def __init__(self,n_channels,alpha=.1,window=256):
        if n_channels<1 or not 0<alpha<1 or window<1:
            raise ValueError("Invalid calibration configuration")
        self.alpha=alpha
        self.samples=[deque(maxlen=window) for _ in range(n_channels)]

    def radii(self):
        result=[]
        for scores in self.samples:
            rank=math.ceil((len(scores)+1)*(1-self.alpha))
            result.append(float(np.sort(scores)[rank-1]) if rank<=len(scores) else math.inf)
        return np.asarray(result)

    def update(self,obs,truth):
        observed=np.asarray(obs["available"],dtype=bool)
        actual=np.asarray(truth["available"],dtype=bool)
        pred=np.asarray(obs["snr_db"],dtype=float)
        target=np.asarray(truth["snr_db"],dtype=float)
        if pred.ndim!=2 or pred.shape!=target.shape or pred.shape!=observed.shape or pred.shape!=actual.shape or pred.shape[0]!=len(self.samples):
            raise ValueError("Mismatched channel matrix")
        if not np.isfinite(pred).all() or not np.isfinite(target).all():
            raise ValueError("Nonfinite channel readings")
        old=self.radii()
        stats=Counter()
        stats["observed_available_entries"]=int(observed.sum())
        stats["observed_available_actual_unavailable_entries"]=int((observed&~actual).sum())
        for channel,history in enumerate(self.samples):
            both=observed[channel]&actual[channel]
            if not both.any():continue
            # One-sided overestimate: only errors reducing lower SNR matter.
            residual=max(0.,float(np.max(pred[channel,both]-target[channel,both])))
            if math.isfinite(old[channel]):
                stats["finite_conditional_checks"]+=1
                stats["finite_conditional_covered"]+=int(residual<=old[channel])
            else:stats["unbounded_conditional_checks"]+=1
            history.append(residual)
        return stats

    def lower(self,obs):
        radii=self.radii()[:,None]
        valid=np.isfinite(radii)
        result=dict(obs)
        result["snr_db"]=np.where(valid,obs["snr_db"]-radii,-300.)
        result["available"]=np.asarray(obs["available"],dtype=bool)&valid
        return result


class RivaRadioEnvironment(RivaEnvironment):
    def __init__(self,*args,single_link=False,link_calibration=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.single_link=bool(single_link)
        self.link_calibration=bool(link_calibration)
        self.legacy_direct_actions=len(self.actions)
        if self.single_link:
            self.actions.extend(AccessAction("OMA",c,r,p)
                for c in range(self.base.n_channels)
                for r in range(self.base.n_ris_configs) for p in (1.,0.))
            self.wait=len(self.actions)
            self.upload=self.wait+1
            self.forward=self.wait+2
            self.n_actions=self.wait+3
        self.link_calibrator=AvailableLinkCalibration(self.base.n_channels)
        self.radio_stats=Counter()

    def reset(self,priority=None):
        self.radio_stats.clear()
        return super().reset(priority)

    def robust_rates(self):
        if not self.link_calibration or not self.conformal:
            return super().robust_rates()
        return evaluate_many(self.link_calibrator.lower(self.obs),self.actions)

    def _masks(self):
        if not self.link_calibration:return super()._masks()
        raw=np.zeros(self.n_actions,dtype=bool)
        robust=raw.copy()
        raw[self.wait]=robust[self.wait]=True
        if self.packet is None or self.outage==1. and self.recovery==0.:
            return raw,robust,robust.copy()
        def feasible(rates):
            eligible=rates[:,0]>=self.required[0]
            if self.second is not None:eligible|=rates[:,1]>=self.required[1]
            return eligible
        raw[:len(self.actions)]=feasible(evaluate_many(self.obs,self.actions))
        robust[:len(self.actions)]=feasible(self.robust_rates())&raw[:len(self.actions)]
        if self.relay_enabled:
            raw[self.upload]=robust[self.upload]=bool(self.upload_packet and self.relay_observed[0])
            raw[self.forward]=robust[self.forward]=bool(self.forward_packet and self.relay_observed[1])
        affordable=robust.copy()
        for i in np.flatnonzero(robust):
            cost=self.action_cost(int(i))
            if i==self.upload:cost+=self.action_cost(self.forward)
            if cost>self.remaining+1e-10:affordable[i]=False
        return raw,robust,affordable

    def step(self,action):
        # Only the offline simulator's feedback after step is used to update.
        obs,truth=self.obs,self.base.measurements
        raw,robust,affordable=self._masks()
        n=len(self.actions)
        self.radio_stats["raw_direct_slots"]+=int(raw[:n].any())
        self.radio_stats["robust_direct_slots"]+=int(robust[:n].any())
        self.radio_stats["affordable_direct_slots"]+=int(affordable[:n].any())
        single=self.legacy_direct_actions<=action<n
        direct=0<=action<n
        state,reward,done,info=super().step(action)
        if self.link_calibration:
            self.radio_stats.update(self.link_calibrator.update(obs,truth))
        if direct:
            self.radio_stats["direct_attempts"]+=1
            self.radio_stats["direct_delivered"]+=info["delivered_count"]
        if single:
            self.radio_stats["single_attempts"]+=1
            self.radio_stats["single_delivered"]+=info["delivered_count"]
        return state,reward,done,info

    def reconstruction_metrics(self):
        result=super().reconstruction_metrics()
        result["radio_diagnostics"]=dict(self.radio_stats)
        return result


class RadioGreedy:
    """Greedy reference using exactly the same extended action set and mask."""
    def __init__(self,env):self.env=env
    def act(self,state,mask,urgency=0.,epsilon=0.):
        e=self.env
        valid=np.flatnonzero(mask[:len(e.actions)])
        if valid.size:
            rates=e.robust_rates()
            direct=max(valid.tolist(),key=lambda i:(
                e.expected_direct_count(rates[i])/e.action_cost(i),
                e.expected_direct_count(rates[i]),-i))
            if mask[e.forward] and 1/e.action_cost(e.forward)>e.expected_direct_count(rates[direct])/e.action_cost(direct):
                return e.forward
            return direct
        if mask[e.forward]:return e.forward
        if mask[e.upload]:return e.upload
        return e.wait
