"""Final matched RIVA comparison with isolated slot-normalization and OMA ablations.
All policies use cold-start masks; QR-DQN trains only on development data.
This is a simulation experiment, not a reproduction of published policies.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np
import torch

from experiments.benchmark_riva_mask_ablation import MaskAblation
from floodai.receiver_uncertainty import key
from experiments.benchmark_energy_rise import SCENARIOS, aggregate, MeanQuantile
from experiments.benchmark_riva import metrics, compare
from experiments.benchmark_riva_context import file_hash, git
from floodai.historical_freshness import load_csv
from floodai.historical_queued_rise import split_history, external_history
from floodai.receiver_uncertainty import ReceiverUncertainty
from floodai.riva_radio_environment import RadioGreedy
from floodai.riva_slot_policy import RivaSlotPolicy
from floodai.riva_policy import RivaPolicy
from experiments.train_flood_rise import episode

POLICIES=("riva","unnormalized","greedy","aoi","qr_dqn","oma_only")
DEFAULT_POLICIES=POLICIES


class FinalEnvironment(MaskAblation):
    def __init__(self,*args,aoi_only=False,oma_only=False,**kwargs):
        self.aoi_only=aoi_only
        self.oma_only=oma_only
        super().__init__(*args,**kwargs)

    def utility(self,p):
        if not self.aoi_only:return super().utility(p)
        if p is None:return 0.
        row=self.payload[p.packet_id]
        old=self.receiver.get(key(row))
        if old is None:return 1.
        if row.observed_at<=old.observed_at:return 0.
        return min(1.,(row.observed_at-old.observed_at).total_seconds()/(60*self.freshness_minutes))

    def _masks(self):
        masks=super()._masks()
        if self.oma_only:
            banned=[i for i,a in enumerate(self.actions) if a.mode!="OMA"]
            for m in masks:m[banned]=False
        return masks


def init_counts(env):
    return [len(h) for h in env.link_calibrator.samples]


def run(a):
    if min(a.seeds,a.episodes,a.steps,a.train_episodes)<1 or a.seed_start<0 or a.seed_start+a.seeds>10000:
        raise ValueError("Positive experiment sizes required")
    if not math.isfinite(a.energy_budget) or a.energy_budget<0:
        raise ValueError("Invalid budget")
    if len(set(a.scenarios))!=len(a.scenarios) or len(set(a.policies))!=len(a.policies):
        raise ValueError("Duplicate scenarios or policies")
    if "riva" not in a.policies:raise ValueError("RIVA reference required")
    torch.set_num_threads(1)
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
                return FinalEnvironment(data,scales,seed=sim_seed,max_steps=a.steps,
                    slot_minutes=15,deadline_minutes=120,channel_context=SCENARIOS[scenario],
                    energy_budget=a.energy_budget,uncertainty_model=uncertainty,
                    scheduler_policy="receiver",relay_enabled=True,dual_stream=True,
                    riva_ranking=policy not in ("greedy","qr_dqn"),
                    single_link=True,link_calibration=True,
                    aoi_only=policy=="aoi",oma_only=policy=="oma_only",
                    variant="coldstart_riva")
            for policy in a.policies:
                if policy=="qr_dqn":
                    dev=make(train,30000+seed,policy)
                    state=dev.reset("HIGH")
                    agent=MeanQuantile(len(state),dev.n_actions,quantiles=21,seed=seed)
                    for k in range(a.train_episodes):
                        epsilon=max(.05,1.-.95*k/max(1,a.train_episodes-1))
                        episode(dev,agent,"HIGH",epsilon,True,64)
                env=make(test,10000+seed,policy)
                if policy=="greedy":agent=RadioGreedy(env)
                elif policy=="unnormalized":agent=RivaPolicy(env,energy_price=.025,lookahead=False)
                elif policy!="qr_dqn":agent=RivaSlotPolicy(env,energy_price=.025,lookahead=False)
                for i in range(a.episodes):
                    pre_counts=init_counts(env)
                    unbounded=int((~np.isfinite(env.link_calibrator.radii())).sum())
                    row=episode(env,agent,"HIGH")
                    row.update(env.reconstruction_metrics())
                    if policy=="oma_only" and (row["noma"] or row["rsma"]):raise AssertionError("OMA-only violated")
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
    result=dict(simulation_only=True,method="Final matched RIVA slot-index and access-mode comparison",
        config=vars(a),input_sha256=hashes,source_commit=git("rev-parse","HEAD"),
        git_status=git("status","--porcelain"),python=sys.version,numpy=np.__version__,
        historical_cutoff=cutoff.isoformat() if cutoff else None,
        partition_type="external" if a.test_input else "chronological_80_20",
        baseline_note="AoI is common-platform adaptation; QR-DQN uses existing reward, finite training budget, no convergence guarantee. Cold-start masks matched; OMA-only restricts actions.",
        torch=torch.__version__,
        summary=summary,
        paired_differences=compare(rows,target="riva"),results=rows)
    with output.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True)
    p.add_argument("--test-input")
    p.add_argument("--output",default="riva_final_matched.json")
    p.add_argument("--policies",nargs="+",choices=POLICIES,default=list(DEFAULT_POLICIES))
    p.add_argument("--train-episodes",type=int,default=300)
    p.add_argument("--seeds",type=int,default=20)
    p.add_argument("--seed-start",type=int,default=14)
    p.add_argument("--episodes",type=int,default=10)
    p.add_argument("--steps",type=int,default=20)
    p.add_argument("--energy-budget",type=float,default=20.)
    p.add_argument("--scenarios",nargs="+",choices=list(SCENARIOS),default=["normal","severe","extreme"])
    run(p.parse_args())


if __name__=="__main__":main()
