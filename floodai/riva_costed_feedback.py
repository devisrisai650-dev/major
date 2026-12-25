"""Experimental costed, selected-link calibration feedback.

Only additional *contemporaneous* SNR reports are restricted and charged.
The inherited delayed noisy CSI matrix and ACKs are still given to every policy.
One reported link/RIS pair costs a configurable normalized energy amount;
reports arrive after the slot, with no separate airtime model. No guarantee
of coverage across unmeasured RIS configurations or under selected sampling.
"""
from collections import Counter
import math

import numpy as np

from floodai.adaptive_access import evaluate, evaluate_many
from floodai.riva_radio_environment import AvailableLinkCalibration, RivaRadioEnvironment

FEEDBACK_POLICIES=("no_report","all_selected","startup_only","value_gate")


def active_entries(action,n_channels):
    """The link/RIS entries involved in this direct allocation."""
    c,r=action.channel,action.ris
    other=(c+1)%n_channels
    if action.mode=="OMA" and action.split==1.:
        return ((c,r),)
    if action.mode=="OMA" and action.split==0.:
        return ((other,r),)
    return ((c,r),(other,r))


class SelectedCalibration(AvailableLinkCalibration):
    """Pool selected RIS residuals by channel, not simultaneous matrix maxima."""
    def __init__(self,n_channels):
        super().__init__(n_channels)
        self.requested=()

    def update(self,obs,truth):
        selected=np.zeros_like(obs["available"],dtype=bool)
        for c,r in self.requested:
            selected[c,r]=True
        # Unrequested true entries never enter calibration statistics.
        partial=dict(obs)
        partial["available"]=np.asarray(obs["available"],dtype=bool)&selected
        return super().update(partial,truth)


class CostedFeedbackEnvironment(RivaRadioEnvironment):
    def __init__(self,*args,feedback_policy="no_report",report_cost=.10,
                 report_price=.025,perturbation_db=3.,**kwargs):
        if feedback_policy not in FEEDBACK_POLICIES:
            raise ValueError("Unknown feedback policy")
        if not all(math.isfinite(v) and v>=0 for v in (report_cost,report_price)) or not math.isfinite(perturbation_db) or perturbation_db<=0:
            raise ValueError("Invalid report cost or price")
        self.feedback_policy=feedback_policy
        self.report_cost=float(report_cost)
        self.report_price=float(report_price)
        self.perturbation_db=float(perturbation_db)
        self.report_stats=Counter()
        self.plan_cache={}
        self.plan_clock=None
        # Disable unused legacy full-matrix scalar calibrator.
        kwargs["conformal"]=False
        kwargs["link_calibration"]=True
        super().__init__(*args,**kwargs)
        self.link_calibrator=SelectedCalibration(self.base.n_channels)

    def reset(self,priority=None):
        self.plan_clock=None
        self.plan_cache.clear()
        self.report_stats.clear()
        self.link_calibrator.requested=()
        return super().reset(priority)

    def robust_rates(self):
        # Provisional zero-margin startup, same as the previous ablation.
        # A selected-sample empirical radius is not a simultaneous bound.
        radii=self.link_calibrator.radii()
        obs=dict(self.obs)
        obs["snr_db"]=self.obs["snr_db"]-np.where(np.isfinite(radii),radii,0.)[:,None]
        return evaluate_many(obs,self.actions)

    def report_plan(self,action):
        if not 0<=action<len(self.actions) or self.feedback_policy=="no_report":
            return ()
        if self.plan_clock!=self.clock:
            self.plan_clock=self.clock
            self.plan_cache.clear()
        if action in self.plan_cache:return self.plan_cache[action]
        a=self.actions[action]
        entries=active_entries(a,self.base.n_channels)
        if self.feedback_policy=="all_selected":
            plan=entries
        elif self.feedback_policy=="startup_only":
            radii=self.link_calibrator.radii()
            plan=tuple((c,r) for c,r in entries if not math.isfinite(radii[c]))
        else:
            # One-step, receiver-value-weighted rate sensitivity proxy.
            # Not an exact expected value of information. No current true CSI.
            raw=evaluate(self.obs,a)
            utility=np.maximum(0.,[self.utility(self.packet),self.utility(self.second)])
            eligible=raw>=self.required
            plan=[]
            for c,r in entries:
                low=dict(self.obs)
                low["snr_db"]=self.obs["snr_db"].copy()
                low["snr_db"][c,r]-=self.perturbation_db
                perturbed=evaluate(low,a)
                sensitivity=np.clip((raw-perturbed)/self.required,0.,1.)
                # Diminishing learning incentive with observed sample count.
                n=len(self.link_calibrator.samples[c])
                gain=float(np.sum(utility*eligible*sensitivity))/(1+n)
                if gain>self.report_price*self.report_cost:
                    plan.append((c,r))
            plan=tuple(plan)
        self.plan_cache[action]=plan
        return plan

    def action_cost(self,action):
        return super().action_cost(action)+self.report_cost*len(self.report_plan(action))

    def step(self,action):
        requested=self.report_plan(action)
        self.link_calibrator.requested=requested
        before=sum(len(h) for h in self.link_calibrator.samples)
        # Count successful measurements separately, including when deque is full.
        obs,truth=self.obs,self.base.measurements
        received=sum(bool(obs["available"][c,r] and truth["available"][c,r]) for c,r in requested)
        try:
            state,reward,done,info=super().step(action)
        finally:
            self.link_calibrator.requested=()
        after=sum(len(h) for h in self.link_calibrator.samples)
        if after-before>received:
            raise AssertionError("Unexpected unrequested calibration samples")
        self.report_stats["reports_requested"]+=len(requested)
        self.report_stats["jointly_available_reports"]+=received
        self.report_stats["report_slots"]+=int(bool(requested))
        return state,reward,done,info

    def reconstruction_metrics(self):
        out=super().reconstruction_metrics()
        out.update(reports_requested=self.report_stats["reports_requested"],
            jointly_available_reports=self.report_stats["jointly_available_reports"],
            report_slots=self.report_stats["report_slots"],
            report_energy=self.report_cost*self.report_stats["reports_requested"],
            final_calibration_counts=[len(h) for h in self.link_calibrator.samples])
        return out
