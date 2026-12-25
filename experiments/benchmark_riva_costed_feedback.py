"""Matched selected-link feedback cost experiment; development only."""
import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np

from floodai.riva_costed_feedback import CostedFeedbackEnvironment, FEEDBACK_POLICIES
from experiments.benchmark_energy_rise import SCENARIOS, aggregate
from experiments.benchmark_riva import metrics, compare
from experiments.benchmark_riva_context import file_hash, git
from floodai.historical_freshness import load_csv
from floodai.historical_queued_rise import split_history
from floodai.receiver_uncertainty import ReceiverUncertainty
from floodai.riva_slot_policy import RivaSlotPolicy
from experiments.train_flood_rise import episode

POLICIES=FEEDBACK_POLICIES


def run(a):
    if min(a.seeds,a.episodes,a.steps)<1 or a.seed_start<0:
        raise ValueError("Positive experiment sizes required")
    if not math.isfinite(a.energy_budget) or a.energy_budget<0 or not math.isfinite(a.report_cost) or a.report_cost<0:
        raise ValueError("Invalid budget")
    if len(set(a.scenarios))!=len(a.scenarios) or len(set(a.policies))!=len(a.policies):
        raise ValueError("Duplicate scenarios/policies")
    output=Path(a.output)
    if output.exists():
        raise FileExistsError(output)
    digest=file_hash(a.input)
    train,test,scales,cutoff=split_history(load_csv(a.input))
    uncertainty=ReceiverUncertainty.fit(train)
    rows=[]
    for scenario in a.scenarios:
        for seed in range(a.seed_start,a.seed_start+a.seeds):
            for policy in a.policies:
                env=CostedFeedbackEnvironment(test,scales,seed=10000+seed,max_steps=a.steps,
                    slot_minutes=15,deadline_minutes=120,channel_context=SCENARIOS[scenario],
                    energy_budget=a.energy_budget,uncertainty_model=uncertainty,
                    scheduler_policy="receiver",relay_enabled=True,dual_stream=True,
                    riva_ranking=True,single_link=True,link_calibration=True,
                    feedback_policy=policy,report_cost=a.report_cost)
                agent=RivaSlotPolicy(env,energy_price=.025,lookahead=False)
                for i in range(a.episodes):
                    row=episode(env,agent,"HIGH")
                    row.update(env.reconstruction_metrics())
                    if row["report_energy"]>row["energy_used"]+1e-8 or row["jointly_available_reports"]>row["reports_requested"] or row["report_slots"]>sum(row[k] for k in ("oma","noma","rsma")):
                        raise AssertionError("Feedback accounting")
                    if row["arrivals"]!=sum(row[k] for k in ("delivered","expired","dropped","pending")):
                        raise AssertionError("Packet accounting")
                    if not -1e-8<=row["energy_used"]<=a.energy_budget+1e-8:
                        raise AssertionError("Energy accounting")
                    if scenario=="partition" and (row["delivered"] or row["energy_used"] or row["wait"]!=a.steps):
                        raise AssertionError("Partition invariant")
                    rows.append(dict(row,scenario=scenario,seed=seed,episode=i,policy=policy,
                                     start=env.start.isoformat()))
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
                    reports_requested=sum(r["reports_requested"] for r in g),
                    jointly_available_reports=sum(r["jointly_available_reports"] for r in g),
                    report_energy=sum(r["report_energy"] for r in g),
                    report_slots=sum(r["report_slots"] for r in g))
    if file_hash(a.input)!=digest:raise ValueError("Input changed during run")
    starts={}
    for row in rows:
        k=(row["scenario"],row["seed"],row["episode"])
        if starts.setdefault(k,row["start"])!=row["start"]:raise AssertionError("Unpaired historical starts")
    result=dict(simulation_only=True,method="Costed selected-link calibration feedback",
        feedback_note="Delayed noisy full matrix and ACKs remain free; selected contemporaneous SNR residual reports charged, no additional airtime assumed",
        config=vars(a),input_sha256={str(a.input):digest},source_commit=git("rev-parse","HEAD"),
        git_status=git("status","--porcelain"),python=sys.version,numpy=np.__version__,
        historical_cutoff=cutoff.isoformat(),summary=summary,
        paired_differences=compare(rows,target="value_gate"),results=rows)
    with output.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True)
    p.add_argument("--output",default="riva_costed_feedback_smoke.json")
    p.add_argument("--policies",nargs="+",choices=POLICIES,default=list(POLICIES))
    p.add_argument("--report-cost",type=float,default=.10)
    p.add_argument("--seeds",type=int,default=1)
    p.add_argument("--seed-start",type=int,default=13)
    p.add_argument("--episodes",type=int,default=4)
    p.add_argument("--steps",type=int,default=20)
    p.add_argument("--energy-budget",type=float,default=20.)
    p.add_argument("--scenarios",nargs="+",choices=list(SCENARIOS),default=list(SCENARIOS))
    run(p.parse_args())


if __name__=="__main__":main()
