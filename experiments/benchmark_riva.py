"""Paired development comparison of RIVA against V4 policies.

Default run needs no neural training. Include learning references explicitly
with --policies. The V4 benchmark and its previous outputs remain unchanged.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import numpy as np
import torch

from experiments.benchmark_energy_rise import SCENARIOS, Reference, MeanQuantile, aggregate
from floodai.core_baselines import DoubleDQN, TabularQ
from floodai.distributional_agent import DistributionalAgent
from floodai.historical_freshness import load_csv
from floodai.historical_queued_rise import split_history, external_history
from floodai.receiver_uncertainty import ReceiverUncertainty
from floodai.riva_policy import RivaEnvironment, RivaPolicy
from floodai.riva_slot_policy import RivaSlotPolicy
from floodai.riva_radio_environment import RivaRadioEnvironment, RadioGreedy
from experiments.train_flood_rise import episode

DEFAULT_POLICIES=("riva","riva_no_lookahead","riva_no_error","greedy",
                  "fifo_greedy","aoi_greedy","no_uncertainty_greedy")
LEARNED=("flood_rise","qr_dqn","dqn","tabular_q","no_relay_rise","single_stream_rise")
RADIO_POLICIES=("riva_slot_single","riva_slot_link","riva_slot_v3","greedy_v3","riva_slot_v3_no_lookahead","riva_slot_v3_no_error")
POLICIES=DEFAULT_POLICIES+LEARNED+("fixed","riva_slot","riva_slot_no_lookahead","riva_slot_no_error")+RADIO_POLICIES
METRICS=("reconstruction_loss","missing_fraction","known_reconstruction_loss",
         "useful_delivery_ratio","energy_per_useful_delivery")


def metrics(rows):
    n=sum(r["reconstruction_targets"] for r in rows)
    missing=sum(r["reconstruction_missing"] for r in rows)
    useful=sum(r["useful_deliveries"] for r in rows)
    arrivals=sum(r["arrivals"] for r in rows)
    return dict(reconstruction_targets=n,reconstruction_missing=missing,
        reconstruction_loss=sum(r["reconstruction_loss_sum"] for r in rows)/n if n else None,
        missing_fraction=missing/n if n else None,
        known_reconstruction_loss=sum(r["reconstruction_known_loss_sum"] for r in rows)/(n-missing) if n>missing else None,
        useful_delivery_ratio=useful/arrivals if arrivals else None,
        energy_per_useful_delivery=sum(r["energy_used"] for r in rows)/useful if useful else None)


def compare(rows,draws=2000,target="riva"):
    """Paired seed differences: RIVA minus baseline, not independent slots.

    Undefined ratios remain null; intervals are descriptive with few seeds.
    """
    rng=np.random.default_rng(2026)
    out=[]
    for scenario in sorted({r["scenario"] for r in rows}):
        g=[r for r in rows if r["scenario"]==scenario]
        by={}
        for r in g:by.setdefault((r["policy"],r["seed"]),[]).append(r)
        values={k:metrics(v) for k,v in by.items()}
        seeds=sorted({r["seed"] for r in g})
        if not any((target,s) in values for s in seeds):continue
        for p in sorted({r["policy"] for r in g}-{target}):
            for metric in METRICS:
                differences=[]
                for s in seeds:
                    x=values[target,s][metric]
                    y=values[p,s][metric]
                    if x is not None and y is not None:differences.append(x-y)
                d=np.array(differences,dtype=float)
                ci=np.quantile(rng.choice(d,(draws,len(d)),replace=True).mean(axis=1),[.025,.975]).tolist() if len(d)>=2 else None
                out.append(dict(scenario=scenario,baseline=p,metric=metric,
                    seed_count=len(d),total_seed_count=len(seeds),
                    difference=float(d.mean()) if len(d) else None,ci95=ci))
    return out


def run(a):
    if min(a.seeds,a.steps,a.eval_episodes,a.train_episodes,a.quantiles,a.batch_size,a.slot_minutes)<1:
        raise ValueError("Positive experiment settings required")
    if not a.policies or len(set(a.policies))!=len(a.policies) or len(set(a.scenarios))!=len(a.scenarios):
        raise ValueError("Distinct policies and scenarios required")
    output=Path(a.output)
    if output.exists():raise FileExistsError(output)
    torch.set_num_threads(1)
    data=load_csv(a.input)
    train,test,scales,cutoff=(external_history(data,load_csv(a.test_input)) if a.test_input else split_history(data))
    uncertainty=ReceiverUncertainty.fit(train)
    rows=[]
    for scenario in a.scenarios:
        for seed in range(a.seeds):
            for policy in a.policies:
                candidate=policy.startswith("riva")
                schedule={"fifo_greedy":"fifo","aoi_greedy":"aoi",
                          "no_uncertainty_greedy":"receiver_no_uncertainty"}.get(policy,"receiver")
                def make(data,s):
                    factory=RivaRadioEnvironment if policy in RADIO_POLICIES else RivaEnvironment
                    extra=dict(single_link=policy!="riva_slot_link",link_calibration=policy!="riva_slot_single") if policy in RADIO_POLICIES else {}
                    return factory(data,scales,seed=s,max_steps=a.steps,
                        channel_context=SCENARIOS[scenario],energy_budget=a.energy_budget,
                        deadline_minutes=a.deadline_minutes,slot_minutes=a.slot_minutes,
                        scheduler_policy=schedule,uncertainty_model=uncertainty,
                        relay_enabled=policy!="no_relay_rise",
                        dual_stream=policy!="single_stream_rise",
                        riva_ranking=candidate,error_aware=policy not in ("riva_no_error","riva_slot_no_error","riva_slot_v3_no_error"),**extra)
                if policy in LEARNED:
                    env=make(train,seed)
                    state=env.reset()
                    if policy=="tabular_q":agent=TabularQ(env.n_actions,seed=seed)
                    elif policy=="dqn":agent=DoubleDQN(len(state),env.n_actions,seed=seed)
                    else:
                        cls=MeanQuantile if policy=="qr_dqn" else DistributionalAgent
                        agent=cls(len(state),env.n_actions,quantiles=a.quantiles,seed=seed)
                    for i in range(a.train_episodes):
                        episode(env,agent,"HIGH",max(.05,1-.95*i/max(1,a.train_episodes-1)),True,a.batch_size)
                evaluation=make(test,10000+seed)
                if candidate:
                    cls=RivaSlotPolicy if policy.startswith("riva_slot") else RivaPolicy
                    agent=cls(evaluation,energy_price=a.energy_price,lookahead=policy not in ("riva_no_lookahead","riva_slot_no_lookahead","riva_slot_v3_no_lookahead"))
                elif policy=="greedy_v3":
                    agent=RadioGreedy(evaluation)
                elif policy not in LEARNED:
                    agent=Reference(evaluation,"fixed" if policy=="fixed" else "greedy")
                for i in range(a.eval_episodes):
                    row=episode(evaluation,agent,"HIGH")
                    row.update(evaluation.reconstruction_metrics())
                    rows.append(dict(row,scenario=scenario,policy=policy,seed=seed,episode=i))
                print(f"{scenario}: seed={seed} policy={policy}",flush=True)
    summary=aggregate(rows)
    for item in summary:
        group=[r for r in rows if (r["scenario"],r["policy"])==(item["scenario"],item["policy"])]
        item.update(metrics(group))
        if "radio_diagnostics" in group[0]:
            counts=Counter()
            for row in group:counts.update(row["radio_diagnostics"])
            n=counts["finite_conditional_checks"]
            item["radio_diagnostics"]=dict(counts,conditional_lower_coverage=counts["finite_conditional_covered"]/n if n else None)
    result=dict(simulation_only=True,algorithm="RIVA_radio_candidate_v3_comparison" if any(p in RADIO_POLICIES for p in a.policies) else ("RIVA_slot_candidate_v2_comparison" if any(p.startswith("riva_slot") for p in a.policies) else "RIVA_candidate_v1"),
        energy_units="normalized_incremental",environment_version="v4_with_reconstruction_metric",
        config=vars(a),partition_type="external" if a.test_input else "chronological_80_20",
        historical_cutoff=cutoff.isoformat() if cutoff else None,
        reconstruction_metric="bounded_normalized_absolute_error_missing_penalty_1",
        summary=summary,paired_riva_differences=compare(rows),paired_riva_slot_differences=compare(rows,target="riva_slot"),paired_riva_v3_differences=compare(rows,target="riva_slot_v3"),results=rows)
    with output.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,allow_nan=False)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True)
    p.add_argument("--test-input")
    p.add_argument("--output",default="riva_benchmark.json")
    p.add_argument("--seeds",type=int,default=3)
    p.add_argument("--eval-episodes",type=int,default=20)
    p.add_argument("--train-episodes",type=int,default=100)
    p.add_argument("--steps",type=int,default=40)
    p.add_argument("--quantiles",type=int,default=21)
    p.add_argument("--batch-size",type=int,default=64)
    p.add_argument("--slot-minutes",type=int,default=15)
    p.add_argument("--deadline-minutes",type=float,default=120.)
    p.add_argument("--energy-budget",type=float,default=40.)
    p.add_argument("--energy-price",type=float,default=.025)
    p.add_argument("--scenarios",nargs="+",choices=list(SCENARIOS),default=list(SCENARIOS))
    p.add_argument("--policies",nargs="+",choices=POLICIES,default=list(DEFAULT_POLICIES))
    run(p.parse_args())


if __name__=="__main__":main()
