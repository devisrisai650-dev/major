"""Offline capacity audit for V4/RIVA. Never use privileged CSI in a policy.

The trace is collected by waiting in the existing environment. The radio,
observation-noise and relay RNGs advance independently of chosen actions.
All ceilings relax arrival timing, deadlines, energy switching costs,
queue capacity and packet identity. They are NOT achievable delivery rates.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import numpy as np

from floodai.adaptive_access import evaluate_many
from experiments.benchmark_energy_rise import SCENARIOS
from floodai.historical_freshness import load_csv
from floodai.historical_queued_rise import split_history, external_history
from floodai.multi_packet_rise import MultiPacketRise
from floodai.receiver_uncertainty import ReceiverUncertainty


def relaxed_capacity(trace):
    """Exact DP for a relaxed aggregate-buffer model on a known trace.

    trace entries are (max direct completions, upload succeeds, forward succeeds).
    At most one action per slot; an initially empty relay, unlimited buffer,
    no deadlines or energy limit. Forward requires a prior successful upload.
    Complexity O(T^2) time, O(T) memory. No learning or implementable oracle.
    """
    best={0:0}
    for direct,upload,forward in trace:
        if direct not in (0,1,2):
            raise ValueError("Invalid direct capacity")
        nxt={}
        def record(buffer,count):
            nxt[buffer]=max(nxt.get(buffer,-1),count)
        for b,n in best.items():
            record(b,n+direct)  # includes WAIT when direct capacity is zero
            if upload:record(b+1,n)
            if forward and b:record(b-1,n+1)
        best=nxt
    return max(best.values())


def collect(env):
    env.reset("HIGH")
    traces={k:[] for k in ("truth","observed","robust")}
    counts=Counter()
    radii=[]
    errors=[]
    available_errors=[]
    while True:
        truth=env.base.measurements
        obs=env.obs
        radius=env.calibrator.radius()
        actual=evaluate_many(truth,env.actions)
        raw=evaluate_many(obs,env.actions)
        robust=np.zeros_like(raw)
        if math.isfinite(radius):
            lower=dict(obs)
            lower["snr_db"]=obs["snr_db"]-radius
            robust=evaluate_many(lower,env.actions)
            radii.append(float(radius))
        else:counts["infinite_radius_slots"]+=1
        diff=np.abs(truth["snr_db"]-obs["snr_db"])
        errors.append(float(np.max(diff)))
        both=np.asarray(truth["available"])&np.asarray(obs["available"])
        available_errors.extend(diff[both].tolist())
        n=np.sum(actual>=env.required,axis=1)
        raw_ok=np.any(raw>=env.required,axis=1)
        robust_ok=np.any(robust>=env.required,axis=1)
        partition=env.outage==1. and env.recovery==0.
        hops=np.asarray(env.relay_up)&(env.relay_uniform>=env.loss)
        observed_hops=np.asarray(env.relay_observed)
        if partition:
            n[:]=0
            raw_ok[:]=False
            robust_ok[:]=False
            hops[:]=False
        d=int(n.max())
        o=int(np.max(np.where(raw_ok,n,0)))
        r=int(np.max(np.where(robust_ok,n,0)))
        for name,capacity in (("truth",d),("observed",o),("robust",r)):
            if capacity:counts[name+"_direct_success_slots"]+=1
            if capacity==2:counts[name+"_dual_success_slots"]+=1
        if raw_ok.any():counts["raw_direct_eligible_slots"]+=1
        if robust_ok.any():counts["robust_direct_eligible_slots"]+=1
        if d and not o:counts["truth_direct_blocked_by_observation_slots"]+=1
        if o and not r:counts["observed_direct_blocked_by_uncertainty_slots"]+=1
        if hops[0]:counts["truth_upload_success_slots"]+=1
        if hops[1]:counts["truth_forward_success_slots"]+=1
        # Diagnostic counterfactual only: single available link, full-slot OMA
        # with unchanged scalar SNR and rate requirement. Not an existing action.
        single=bool(np.any(truth["available"] & (np.log2(1+10**(truth["snr_db"]/10))>=env.required[0])))
        if single and not partition:counts["hypothetical_single_link_slots"]+=1
        if single and not d and not partition:counts["single_link_without_existing_direct_slots"]+=1
        traces["truth"].append((d,bool(hops[0]),bool(hops[1])))
        for name,capacity in (("observed",o),("robust",r)):
            traces[name].append((capacity,bool(hops[0] and observed_hops[0]),bool(hops[1] and observed_hops[1])))
        _,_,done,_=env.step(env.wait)
        if done:break
    arrivals=env.scheduler.arrivals
    steps=len(traces["truth"])
    # Each non-wait operation costs >=1.25, each delivers at most two packets.
    # This independent universal energy bound ignores the extra relay hops.
    energy_cap=2*math.floor((env.energy_budget+1e-10)/1.25)
    bounds={name:min(arrivals,relaxed_capacity(trace),energy_cap) for name,trace in traces.items()}
    def median(x):return float(np.median(x)) if x else None
    return dict(steps=steps,arrivals=arrivals,energy_only_capacity=energy_cap,
        start=env.start.isoformat(),capacity=bounds,
        relaxed_capacity={name:relaxed_capacity(trace) for name,trace in traces.items()},
        counts=dict(counts),median_finite_radius_db=median(radii),
        median_matrix_max_residual_db=median(errors),
        median_jointly_available_link_abs_residual_db=median(available_errors))


def run(a):
    if min(a.seeds,a.episodes,a.steps)<1:raise ValueError("Positive sizes required")
    output=Path(a.output)
    if output.exists():raise FileExistsError(output)
    data=load_csv(a.input)
    train,test,scales,cutoff=(external_history(data,load_csv(a.test_input)) if a.test_input else split_history(data))
    uncertainty=ReceiverUncertainty.fit(train)
    rows=[]
    for scenario in a.scenarios:
        for seed in range(a.seeds):
            env=MultiPacketRise(test,scales,seed=10000+seed,max_steps=a.steps,
                channel_context=SCENARIOS[scenario],energy_budget=a.energy_budget,
                slot_minutes=a.slot_minutes,deadline_minutes=a.deadline_minutes,
                uncertainty_model=uncertainty)
            for episode in range(a.episodes):
                rows.append(dict(collect(env),scenario=scenario,seed=seed,episode=episode))
            print(f"{scenario}: seed={seed} audit complete",flush=True)
    summary=[]
    for scenario in a.scenarios:
        g=[r for r in rows if r["scenario"]==scenario]
        counts=Counter()
        for r in g:counts.update(r["counts"])
        arrivals=sum(r["arrivals"] for r in g)
        caps={k:sum(r["capacity"][k] for r in g) for k in ("truth","observed","robust")}
        summary.append(dict(scenario=scenario,steps=sum(r["steps"] for r in g),
            arrivals=arrivals,capacity=caps,capacity_ratio={k:v/max(1,arrivals) for k,v in caps.items()},
            counts=dict(counts)))
    result=dict(simulation_only=True,config=vars(a),method="optimistic_relaxed_trace_bound",
        historical_cutoff=cutoff.isoformat() if cutoff else None,
        summary=summary,results=rows)
    with output.open("x",encoding="utf-8") as stream:json.dump(result,stream,indent=2,allow_nan=False)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True)
    p.add_argument("--test-input")
    p.add_argument("--output",default="channel_capacity_audit.json")
    p.add_argument("--seeds",type=int,default=1)
    p.add_argument("--episodes",type=int,default=4)
    p.add_argument("--steps",type=int,default=20)
    p.add_argument("--slot-minutes",type=int,default=15)
    p.add_argument("--deadline-minutes",type=float,default=120.)
    p.add_argument("--energy-budget",type=float,default=40.)
    p.add_argument("--scenarios",nargs="+",choices=list(SCENARIOS),default=list(SCENARIOS))
    run(p.parse_args())

if __name__=="__main__":main()
