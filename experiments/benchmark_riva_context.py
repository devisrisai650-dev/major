"""Research extension benchmark; does not replace existing results.

All policies use the same V3 radio capabilities and causal observation model.
AoI and VoI are explicitly common-platform adaptations, not exact published
policy reproductions. QR-DQN uses the existing simulator reward.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
import torch

from experiments.benchmark_energy_rise import SCENARIOS, MeanQuantile, aggregate
from experiments.benchmark_riva import metrics, compare
from floodai.historical_freshness import load_csv
from floodai.historical_queued_rise import split_history, external_history
from floodai.receiver_uncertainty import ReceiverUncertainty
from floodai.riva_radio_environment import RadioGreedy
from floodai.riva_slot_policy import RivaSlotPolicy
from floodai.riva_context_feedback import ContextRiva, ResearchEnvironment
from experiments.train_flood_rise import episode

POLICIES=("context_riva","frozen_riva","greedy_v3","aoi_index","voi_index","qr_dqn_v3")


def file_hash(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def git(*args):
    try:
        return subprocess.check_output(["git",*args],text=True,stderr=subprocess.DEVNULL).strip()
    except (OSError,subprocess.CalledProcessError):
        return None


def run(a):
    if min(a.seeds,a.steps,a.eval_episodes,a.train_episodes,a.quantiles,a.batch_size)<1 or a.seed_start<0:
        raise ValueError("Positive settings required")
    if len(set(a.policies))!=len(a.policies) or len(set(a.scenarios))!=len(a.scenarios):
        raise ValueError("Duplicate experiment settings")
    output=Path(a.output)
    if output.exists():raise FileExistsError(output)
    torch.set_num_threads(1)
    inputs={str(a.input):file_hash(a.input)}
    if a.test_input:inputs[str(a.test_input)]=file_hash(a.test_input)
    train,test,scales,cutoff=(external_history(load_csv(a.input),load_csv(a.test_input))
                             if a.test_input else split_history(load_csv(a.input)))
    uncertainty=ReceiverUncertainty.fit(train)
    rows=[]
    for scenario in a.scenarios:
        for seed in range(a.seed_start,a.seed_start+a.seeds):
            for policy in a.policies:
                kind={"aoi_index":"aoi","voi_index":"voi"}.get(policy,"riva")
                ranking=policy not in ("greedy_v3","qr_dqn_v3")
                def make(data,s):
                    return ResearchEnvironment(data,scales,seed=s,max_steps=a.steps,
                        channel_context=SCENARIOS[scenario],energy_budget=a.energy_budget,
                        deadline_minutes=120,slot_minutes=15,scheduler_policy="receiver",
                        uncertainty_model=uncertainty,relay_enabled=True,dual_stream=True,
                        riva_ranking=ranking,error_aware=True,single_link=True,
                        link_calibration=True,utility_kind=kind)
                if policy=="qr_dqn_v3":
                    env=make(train,seed)
                    state=env.reset("HIGH")
                    agent=MeanQuantile(len(state),env.n_actions,quantiles=a.quantiles,seed=seed)
                    for i in range(a.train_episodes):
                        episode(env,agent,"HIGH",max(.05,1-.95*i/max(1,a.train_episodes-1)),
                                True,a.batch_size)
                env=make(test,10000+seed)
                if policy=="context_riva":
                    agent=ContextRiva(env,energy_price=.025,lookahead=False)
                elif policy=="greedy_v3":
                    agent=RadioGreedy(env)
                elif policy!="qr_dqn_v3":
                    agent=RivaSlotPolicy(env,energy_price=.025,lookahead=False)
                for i in range(a.eval_episodes):
                    row=episode(env,agent,"HIGH")
                    row.update(env.reconstruction_metrics())
                    rows.append(dict(row,scenario=scenario,policy=policy,seed=seed,episode=i))
                print(f"{scenario}: seed={seed} policy={policy}",flush=True)
    summaries=aggregate(rows)
    for item in summaries:
        group=[r for r in rows if r["scenario"]==item["scenario"] and r["policy"]==item["policy"]]
        item.update(metrics(group))
        n=sum(r["feedback_checks"] for r in group)
        item.update(feedback_checks=n,
            selected_stream_brier_context=sum(r["brier_context_sum"] for r in group)/n if n else None,
            selected_stream_brier_mode=sum(r["brier_mode_sum"] for r in group)/n if n else None,
            no_useful_delivery_episodes=sum(r["useful_deliveries"]==0 for r in group),
            undefined_delay_episodes=sum(r["mean_delay_minutes"] is None for r in group),
            undefined_aoi_episodes=sum(r["mean_aoi_minutes"] is None for r in group))
    if any(file_hash(p)!=h for p,h in inputs.items()):
        raise ValueError("Input changed during experiment")
    result=dict(simulation_only=True,algorithm="RIVA_context_feedback_experiment",
        config=vars(a),input_sha256=inputs,source_commit=git("rev-parse","HEAD"),
        git_status=git("status","--porcelain"),python=sys.version,
        numpy=np.__version__,torch=torch.__version__,energy_units="normalized_incremental",
        historical_cutoff=cutoff.isoformat() if cutoff else None,
        summary=summaries,paired_differences=compare(rows,target="context_riva"),results=rows)
    with output.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True)
    p.add_argument("--test-input")
    p.add_argument("--output",default="riva_context_smoke.json")
    p.add_argument("--seed-start",type=int,default=0)
    p.add_argument("--seeds",type=int,default=1)
    p.add_argument("--eval-episodes",type=int,default=4)
    p.add_argument("--train-episodes",type=int,default=100)
    p.add_argument("--steps",type=int,default=20)
    p.add_argument("--energy-budget",type=float,default=20.)
    p.add_argument("--quantiles",type=int,default=21)
    p.add_argument("--batch-size",type=int,default=64)
    p.add_argument("--scenarios",nargs="+",choices=list(SCENARIOS),default=list(SCENARIOS))
    p.add_argument("--policies",nargs="+",choices=POLICIES,default=list(POLICIES[:-1]))
    run(p.parse_args())


if __name__=="__main__":main()
