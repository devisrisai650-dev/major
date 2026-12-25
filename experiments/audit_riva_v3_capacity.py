"""Offline V3 trace capacity bounds, collected during actual frozen RIVA episodes.

Relax packet identities, deadlines, arrival timing, queue capacity, RIS switching
costs and online information constraints. Bound is conditional on the recorded
trace; not an achievable policy, physical capacity theorem or oracle agent.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path

import numpy as np

from floodai.adaptive_access import evaluate_many
from experiments.benchmark_energy_rise import SCENARIOS
from experiments.benchmark_riva_context import file_hash, git
from floodai.energy_historical_rise import MODE_COST
from floodai.historical_freshness import load_csv
from floodai.historical_queued_rise import split_history, external_history
from floodai.receiver_uncertainty import ReceiverUncertainty
from floodai.riva_radio_environment import RivaRadioEnvironment
from floodai.riva_slot_policy import RivaSlotPolicy
from experiments.train_flood_rise import episode

LEVELS=("truth","observed","robust")


def capacity(trace, budget, arrivals):
    """Max count in relaxed recorded trace, exact integer-cent energy DP.

    Each slot: ([(direct successes, minimum cost in cents), ...], upload
    possible, forward possible). Relay requires earlier upload. State maps
    (buffered, delivered) to minimum cost; wait is always possible.
    """
    best={(0,0):0}
    for direct,upload,forward in trace:
        nxt={}
        def record(b,n,c):
            if c<=budget and n<=arrivals:
                k=(b,n)
                nxt[k]=min(nxt.get(k,budget+1),c)
        for (b,n),c in best.items():
            record(b,n,c)
            for count,cost in direct:
                # Relax direct delivery count to any subset of successful streams.
                for k in range(1,count+1):
                    record(b,n+k,c+cost)
            if upload and b<arrivals:record(b+1,n,c+125)
            if forward and b:record(b-1,n+1,c+135)
        best=nxt
    return max(n for b,n in best)


class AuditEnvironment(RivaRadioEnvironment):
    def reset(self,priority=None):
        self.traces={k:[] for k in LEVELS}
        self.capacity_counts=Counter()
        return super().reset(priority)

    def step(self,action):
        n=len(self.actions)
        truth=evaluate_many(self.base.measurements,self.actions)
        observed=evaluate_many(self.obs,self.actions)
        robust=self.robust_rates()
        actual=(truth>=self.required).sum(axis=1)
        raw=(observed>=self.required).any(axis=1)
        calibrated=(robust>=self.required).any(axis=1)&raw
        hops=np.asarray(self.relay_up)&(self.relay_uniform>=self.loss)
        observed_hops=np.asarray(self.relay_observed)
        if self.outage==1. and self.recovery==0.:
            actual[:]=0
            raw[:]=False
            calibrated[:]=False
            hops[:]=False
        costs=[round(100*(1.15+MODE_COST[a.mode])) for a in self.actions]
        for name,allowed,relay in (
            ("truth",np.ones(n,dtype=bool),hops),
            ("observed",raw,hops&observed_hops),
            ("robust",calibrated,hops&observed_hops)):
            options={}
            for i in np.flatnonzero(allowed & (actual>0)):
                count=int(actual[i])
                options[count]=min(options.get(count,10**9),costs[i])
            self.traces[name].append((sorted(options.items()),bool(relay[0]),bool(relay[1])))
            self.capacity_counts[name+"_direct_success_slots"]+=int(bool(options))
            self.capacity_counts[name+"_dual_success_slots"]+=int(2 in options)
            self.capacity_counts[name+"_upload_success_slots"]+=int(relay[0])
            self.capacity_counts[name+"_forward_success_slots"]+=int(relay[1])
        self.capacity_counts["truth_direct_blocked_observed"]+=int(bool(actual.any()) and not bool((actual>0)[raw].any()))
        self.capacity_counts["observed_direct_blocked_robust"]+=int(bool((actual>0)[raw].any()) and not bool((actual>0)[calibrated].any()))
        # This observer never changes the chosen action, RNG, or online state.
        return super().step(action)


def run(a):
    if min(a.seeds,a.episodes,a.steps)<1 or a.seed_start<0 or not math.isfinite(a.energy_budget) or a.energy_budget<0:
        raise ValueError("Invalid experiment settings")
    if len(set(a.scenarios))!=len(a.scenarios):raise ValueError("Duplicate scenarios")
    output=Path(a.output)
    if output.exists():raise FileExistsError(output)
    hashes={str(a.input):file_hash(a.input)}
    data=load_csv(a.input)
    if a.test_input:
        hashes[str(a.test_input)]=file_hash(a.test_input)
        train,test,scales,cutoff=external_history(data,load_csv(a.test_input))
    else:train,test,scales,cutoff=split_history(data)
    uncertainty=ReceiverUncertainty.fit(train)
    rows=[]
    budget=math.floor(a.energy_budget*100+1e-8)
    for scenario in a.scenarios:
        for seed in range(a.seed_start,a.seed_start+a.seeds):
            env=AuditEnvironment(test,scales,seed=10000+seed,max_steps=a.steps,
                slot_minutes=15,deadline_minutes=120,channel_context=SCENARIOS[scenario],
                energy_budget=a.energy_budget,uncertainty_model=uncertainty,
                riva_ranking=True,single_link=True,link_calibration=True)
            agent=RivaSlotPolicy(env,energy_price=.025,lookahead=False)
            for e in range(a.episodes):
                row=episode(env,agent,"HIGH")
                caps={k:capacity(env.traces[k],budget,row["arrivals"]) for k in LEVELS}
                free={k:capacity(env.traces[k],a.steps*140,row["arrivals"]) for k in LEVELS}
                if not row["delivered"]<=caps["robust"]<=caps["observed"]<=caps["truth"]<=free["truth"]:
                    raise AssertionError("Non-nested bounds or actual delivery exceeds bound")
                rows.append(dict(row,scenario=scenario,seed=seed,episode=e,
                    start=env.start.isoformat(),capacity=caps,unlimited_energy_capacity=free,
                    counts=dict(env.capacity_counts),**env.reconstruction_metrics()))
            print(f"{scenario}: seed={seed} audit complete",flush=True)
    summary=[]
    for scenario in a.scenarios:
        group=[r for r in rows if r["scenario"]==scenario]
        arrivals=sum(r["arrivals"] for r in group)
        caps={k:sum(r["capacity"][k] for r in group) for k in LEVELS}
        free={k:sum(r["unlimited_energy_capacity"][k] for r in group) for k in LEVELS}
        delivered=sum(r["delivered"] for r in group)
        counts=Counter()
        for r in group:counts.update(r["counts"])
        summary.append(dict(scenario=scenario,arrivals=arrivals,
            steps=sum(r["steps"] for r in group),delivered=delivered,
            useful=sum(r["useful_deliveries"] for r in group),
            capacity=caps,unlimited_energy_capacity=free,
            counts=dict(counts),decomposition=dict(
                physical_relaxation_gap=arrivals-free["truth"],
                energy_relaxation_gap=free["truth"]-caps["truth"],
                observation_gap=caps["truth"]-caps["observed"],
                calibration_gap=caps["observed"]-caps["robust"],
                residual_relaxation_gap=caps["robust"]-delivered)))
    if any(file_hash(p)!=h for p,h in hashes.items()):raise ValueError("Inputs changed")
    result=dict(simulation_only=True,method="V3 recorded-trace optimistic energy-aware capacity bound",
        config=vars(a),input_sha256=hashes,source_commit=git("rev-parse","HEAD"),
        git_status=git("status","--porcelain"),
        historical_cutoff=cutoff.isoformat() if cutoff else None,
        summary=summary,results=rows)
    with output.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True)
    p.add_argument("--test-input")
    p.add_argument("--output",default="riva_v3_capacity_audit.json")
    p.add_argument("--seeds",type=int,default=3)
    p.add_argument("--seed-start",type=int,default=0)
    p.add_argument("--episodes",type=int,default=10)
    p.add_argument("--steps",type=int,default=20)
    p.add_argument("--energy-budget",type=float,default=20.)
    p.add_argument("--scenarios",nargs="+",choices=list(SCENARIOS),default=list(SCENARIOS))
    run(p.parse_args())


if __name__=="__main__":main()
