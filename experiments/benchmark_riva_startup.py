"""Independent-seed startup validation on matched V3 masks.
Warm reference uses separately simulated development calibration samples.
No claimed coverage guarantee or physical deployment validation.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np

from experiments.benchmark_riva_mask_ablation import MaskAblation
from floodai.receiver_uncertainty import key
from experiments.benchmark_energy_rise import SCENARIOS, aggregate
from experiments.benchmark_riva import metrics, compare
from experiments.benchmark_riva_context import file_hash, git
from floodai.historical_freshness import load_csv
from floodai.historical_queued_rise import split_history, external_history
from floodai.receiver_uncertainty import ReceiverUncertainty
from floodai.riva_radio_environment import RadioGreedy
from floodai.riva_slot_policy import RivaSlotPolicy
from experiments.train_flood_rise import episode

POLICIES=("frozen_riva","coldstart_riva","coldstart_greedy","coldstart_aoi","warm_frozen","raw_mask_riva")
DEFAULT_POLICIES=POLICIES[:-1]


class StartupEnvironment(MaskAblation):
    def __init__(self,*args,aoi_only=False,**kwargs):
        self.aoi_only=aoi_only
        super().__init__(*args,**kwargs)

    def utility(self,p):
        if not self.aoi_only:
            return super().utility(p)
        if p is None:return 0.
        row=self.payload[p.packet_id]
        old=self.receiver.get(key(row))
        if old is None:return 1.
        if row.observed_at<=old.observed_at:return 0.
        return min(1.,(row.observed_at-old.observed_at).total_seconds()/(60*self.freshness_minutes))


class WaitOnly:
    def __init__(self,env):self.env=env
    def act(self,state,mask,urgency=0.,epsilon=0.):return self.env.wait


def init_counts(env):
    return [len(h) for h in env.link_calibrator.samples]


def run(a):
    if min(a.seeds,a.episodes,a.steps,a.warmup_episodes)<1 or a.seed_start<0 or a.seed_start+a.seeds>10000:
        raise ValueError("Positive experiment sizes required")
    if not math.isfinite(a.energy_budget) or a.energy_budget<0:
        raise ValueError("Invalid budget")
    if len(set(a.scenarios))!=len(a.scenarios) or len(set(a.policies))!=len(a.policies):
        raise ValueError("Duplicate scenarios or policies")
    if "frozen_riva" not in a.policies:raise ValueError("Frozen reference required")
    output=Path(a.output)
    if output.exists():
        raise FileExistsError(output)
    hashes={str(a.input):file_hash(a.input)}
    data=load_csv(a.input)
    if a.test_input:
        hashes[str(a.test_input)]=file_hash(a.test_input)
        train,test,scales,cutoff=external_history(data,load_csv(a.test_input))
    else:
        train,test,scales,cutoff=split_history(data)
    uncertainty=ReceiverUncertainty.fit(train)
    rows=[]
    for scenario in a.scenarios:
        for seed in range(a.seed_start,a.seed_start+a.seeds):
            def make(data,sim_seed,policy):
                variant=("frozen_riva" if policy=="warm_frozen" else
                         "coldstart_riva" if policy.startswith("coldstart_") else policy)
                return StartupEnvironment(data,scales,seed=sim_seed,max_steps=a.steps,
                    slot_minutes=15,deadline_minutes=120,channel_context=SCENARIOS[scenario],
                    energy_budget=a.energy_budget,uncertainty_model=uncertainty,
                    scheduler_policy="receiver",relay_enabled=True,dual_stream=True,
                    riva_ranking=policy!="coldstart_greedy",single_link=True,link_calibration=True,
                    aoi_only=policy=="coldstart_aoi",variant=variant)
            prior=None
            if "warm_frozen" in a.policies:
                dev=make(train,30000+seed,"frozen_riva")
                for _ in range(a.warmup_episodes):
                    episode(dev,WaitOnly(dev),"HIGH")
                prior=[tuple(h) for h in dev.link_calibrator.samples]
            for policy in a.policies:
                env=make(test,10000+seed,policy)
                if policy=="warm_frozen":
                    for dest,source in zip(env.link_calibrator.samples,prior):
                        dest.extend(source)
                agent=(RadioGreedy(env) if policy=="coldstart_greedy" else
                       RivaSlotPolicy(env,energy_price=.025,lookahead=False))
                for i in range(a.episodes):
                    pre_counts=init_counts(env)
                    unbounded=int((~np.isfinite(env.link_calibrator.radii())).sum())
                    row=episode(env,agent,"HIGH")
                    row.update(env.reconstruction_metrics())
                    if row["arrivals"]!=sum(row[k] for k in ("delivered","expired","dropped","pending")):
                        raise AssertionError("Packet accounting")
                    if not -1e-8<=row["energy_used"]<=a.energy_budget+1e-8:
                        raise AssertionError("Energy accounting")
                    if scenario=="partition" and (row["delivered"] or row["energy_used"] or row["wait"]!=a.steps):
                        raise AssertionError("Partition invariant")
                    rows.append(dict(row,scenario=scenario,seed=seed,episode=i,policy=policy,
                                     start=env.start.isoformat(),initial_calibration_counts=pre_counts,
                                     initial_unbounded_channels=unbounded))
                print(f"{scenario}: seed={seed} policy={policy}",flush=True)
    summary=aggregate(rows)
    for item in summary:
        g=[r for r in rows if r["scenario"]==item["scenario"] and r["policy"]==item["policy"]]
        item.update(metrics(g))
        n=sum(r["radio_diagnostics"].get("direct_attempts",0) for r in g)
        delivered=sum(r["radio_diagnostics"].get("direct_delivered",0) for r in g)
        item.update(direct_attempts=n,direct_delivered=delivered,
                    direct_packets_per_attempt=delivered/n if n else None,
                    undefined_delay_episodes=sum(r["mean_delay_minutes"] is None for r in g),
                    undefined_aoi_episodes=sum(r["mean_aoi_minutes"] is None for r in g),
                    no_useful_delivery_episodes=sum(r["useful_deliveries"]==0 for r in g),
                    episodes_initially_uncalibrated=sum(r["initial_unbounded_channels"]>0 for r in g),
                    first_episode_useful=sum(r["useful_deliveries"] for r in g if r["episode"]==0),
                    first_episode_targets=sum(r["reconstruction_targets"] for r in g if r["episode"]==0),
                    first_episode_missing=sum(r["reconstruction_missing"] for r in g if r["episode"]==0))
    if any(file_hash(p)!=h for p,h in hashes.items()):raise ValueError("Input changed during run")
    starts={}
    for row in rows:
        k=(row["scenario"],row["seed"],row["episode"])
        if starts.setdefault(k,row["start"])!=row["start"]:raise AssertionError("Unpaired historical starts")
    result=dict(simulation_only=True,method="V3 matched startup validation",
        config=vars(a),input_sha256=hashes,source_commit=git("rev-parse","HEAD"),
        git_status=git("status","--porcelain"),python=sys.version,numpy=np.__version__,
        historical_cutoff=cutoff.isoformat() if cutoff else None,
        partition_type="external" if a.test_input else "chronological_80_20",
        warmup_note="Independent development simulation with full post-slot CSI; collection cost excluded from evaluation",
        summary=summary,
        paired_differences=compare(rows,target="frozen_riva"),results=rows)
    with output.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True)
    p.add_argument("--test-input")
    p.add_argument("--output",default="riva_startup_validation.json")
    p.add_argument("--policies",nargs="+",choices=POLICIES,default=list(DEFAULT_POLICIES))
    p.add_argument("--warmup-episodes",type=int,default=10)
    p.add_argument("--seeds",type=int,default=5)
    p.add_argument("--seed-start",type=int,default=3)
    p.add_argument("--episodes",type=int,default=10)
    p.add_argument("--steps",type=int,default=20)
    p.add_argument("--energy-budget",type=float,default=20.)
    p.add_argument("--scenarios",nargs="+",choices=list(SCENARIOS),default=["normal","severe","extreme"])
    run(p.parse_args())


if __name__=="__main__":main()
