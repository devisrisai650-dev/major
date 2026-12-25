"""Paired historical replay / synthetic radio comparison.
All policies have the same energy budget, action costs, channel seeds and
observation availability. Results are simulation evidence, not field validation.
"""
import argparse
import json
from pathlib import Path
import numpy as np
import torch
from floodai.adaptive_access import evaluate
from floodai.distributional_agent import DistributionalAgent
from floodai.cooperative_historical_rise import CooperativeHistoricalRise
from floodai.multi_packet_rise import MultiPacketRise, WAIT_REASONS
from floodai.adaptive_access import evaluate_many
from floodai.core_baselines import DoubleDQN, TabularQ
from floodai.historical_freshness import load_csv
from floodai.historical_queued_rise import split_history, external_history
from experiments.train_flood_rise import episode
from floodai.receiver_uncertainty import ReceiverUncertainty

class Reference:
    def __init__(self,env,kind):
        self.env=env
        self.kind=kind
        self.fixed=next(i for i,a in enumerate(env.actions)
                        if a.mode=="OMA" and a.channel==0 and a.ris==0 and a.split==.8)
    def act(self,state,mask,urgency=0.,epsilon=0.):
        if self.kind=="fixed":
            return self.fixed if mask[self.fixed] else self.env.wait
        obs=dict(self.env.obs)
        radius=self.env.calibrator.radius() if self.env.conformal else 0.
        obs["snr_db"]=obs["snr_db"]-radius
        if isinstance(self.env,MultiPacketRise):
            valid=np.flatnonzero(mask[:len(self.env.actions)])
            if valid.size:
                r=evaluate_many(obs,self.env.actions)
                # Maximize predicted packet completions per normalized unit.
                direct=max(valid.tolist(),key=lambda i:(
                    self.env.expected_direct_count(r[i])/self.env.action_cost(i),
                    self.env.expected_direct_count(r[i]),-i))
                if mask[self.env.forward] and (1/self.env.action_cost(self.env.forward)>
                    self.env.expected_direct_count(r[direct])/self.env.action_cost(direct)):
                    return self.env.forward
                return direct
            if mask[self.env.forward]:return self.env.forward
            if mask[self.env.upload]:return self.env.upload
            return self.env.wait
        if mask[self.env.forward]:
            return self.env.forward
        valid=[int(i) for i in np.flatnonzero(mask) if i<len(self.env.actions)]
        if not valid:
            return self.env.upload if mask[self.env.upload] else self.env.wait
        # Minimize assumed energy first, then maximize conservative primary rate.
        return max(valid,key=lambda i:(-self.env.action_cost(i),
                      evaluate(obs,self.env.actions[i])[0],-i))

class MeanQuantile(DistributionalAgent):
    def act(self,state,mask,urgency=0.,epsilon=0.):
        return super().act(state,mask,0.,epsilon)
    def remember(self,state,action,reward,next_state,done,next_mask,next_urgency=0.):
        return super().remember(state,action,reward,next_state,done,next_mask,0.)

SCENARIOS={
    "normal":{"rain_mm":0.,"node_outage_probability":0.,"node_recovery_probability":.5},
    "severe":{"rain_mm":30.,"node_outage_probability":.25,"node_recovery_probability":.2},
    "extreme":{"rain_mm":60.,"node_outage_probability":.55,"node_recovery_probability":.1},
    "partition":{"rain_mm":60.,"node_outage_probability":1.,"node_recovery_probability":0.},
}

def aggregate(rows):
    out=[]
    for scenario in sorted({r["scenario"] for r in rows}):
        for policy in sorted({r["policy"] for r in rows}):
            group=[r for r in rows if r["scenario"]==scenario and r["policy"]==policy]
            if not group: continue
            arrivals=sum(r["arrivals"] for r in group)
            useful=sum(r["useful_deliveries"] for r in group)
            energy=sum(r["energy_used"] for r in group)
            evaluated=sum(r["receiver_interval_evaluated"] for r in group)
            covered=sum(r["receiver_interval_covered"] for r in group)
            item={"scenario":scenario,"policy":policy,"episodes":len(group),
                "arrivals":arrivals,"packet_delivery_ratio":sum(r["delivered"] for r in group)/max(1,arrivals),
                "useful_delivery_ratio":useful/max(1,arrivals),
                "expiration_ratio":sum(r["expired"] for r in group)/max(1,arrivals),
                "delivered_value":sum(r["delivered_value"] for r in group),
                "energy_used":energy,"energy_per_useful_delivery":energy/useful if useful else None,
                "relay_attempts":sum(r["relay_attempts"] for r in group),
                "relay_deliveries":sum(r["relay_deliveries"] for r in group),
                "receiver_interval_evaluated":evaluated,"receiver_interval_coverage":covered/evaluated if evaluated else None,
                "receiver_series_fraction":float(np.mean([r["mean_receiver_series_fraction"] for r in group]))}
            if "packets_per_slot" in group[0]:
                slots=sum(r["steps"] for r in group)
                item.update(packets_per_slot=sum(r["delivered"] for r in group)/slots,
                    dual_delivered_slots=sum(r["dual_delivered_slots"] for r in group),
                    wait_reasons={k:sum(r["wait_"+k] for r in group) for k in WAIT_REASONS},
                    feasibility_slots={k:sum(r["slots_"+k] for r in group) for k in ("observed_feasible","robust_feasible","affordable_feasible","two_payloads_available")})
                for metric in ("mean_delay_minutes","mean_aoi_minutes"):
                    values=[r[metric] for r in group if r[metric] is not None]
                    item[metric]=float(np.mean(values)) if values else None
            out.append(item)
    return out

def paired_intervals(rows, draws=2000):
    """Bootstrap paired seed clusters, not individual messages or episodes."""
    rng=np.random.default_rng(2026)
    out=[]
    for scenario in sorted({r["scenario"] for r in rows}):
        group=[r for r in rows if r["scenario"]==scenario]
        seeds=sorted({r["seed"] for r in group})
        for baseline in sorted({r["policy"] for r in group}-{"flood_rise"}):
            differences=[]
            for seed in seeds:
                def metric(policy):
                    g=[r for r in group if r["seed"]==seed and r["policy"]==policy]
                    return sum(r["useful_deliveries"] for r in g)/max(1,sum(r["arrivals"] for r in g))
                differences.append(metric("flood_rise")-metric(baseline))
            d=np.asarray(differences)
            bounds=np.quantile(rng.choice(d,(draws,len(d)),replace=True).mean(axis=1),[.025,.975]) if len(d)>=2 else None
            out.append(dict(scenario=scenario,baseline=baseline,seed_count=len(d),
                useful_delivery_difference=float(d.mean()),
                ci95=[float(x) for x in bounds] if bounds is not None else None))
    return out

def run(a):
    if min(a.seeds,a.train_episodes,a.eval_episodes,a.steps,a.quantiles,a.batch_size)<1:
        raise ValueError("Positive experiment sizes required")
    torch.set_num_threads(1)
    output=Path(a.output)
    if output.exists(): raise FileExistsError(output)
    data=load_csv(a.input)
    train,test,scales,cutoff=(external_history(data,load_csv(a.test_input)) if a.test_input else split_history(data))
    uncertainty=ReceiverUncertainty.fit(train)
    multi=getattr(a,"multi_packet",False)
    policies=("fixed","greedy","fifo_greedy","aoi_greedy","no_uncertainty_greedy","tabular_q","dqn","qr_dqn","no_relay_rise","flood_rise")
    if multi:policies+=("single_stream_rise",)
    rows=[]
    for scenario in a.scenarios:
        for seed in range(a.seeds):
            for policy in policies:
                schedule={"fifo_greedy":"fifo","aoi_greedy":"aoi","no_uncertainty_greedy":"receiver_no_uncertainty"}.get(policy,"receiver")
                def make(data,s):
                    factory=MultiPacketRise if multi else CooperativeHistoricalRise
                    extra=dict(deadline_minutes=a.deadline_minutes,dual_stream=policy!="single_stream_rise") if multi else {}
                    return factory(data,scales,seed=s,max_steps=a.steps,
                        relay_enabled=policy!="no_relay_rise",
                        channel_context=SCENARIOS[scenario],energy_budget=a.energy_budget,
                        scheduler_policy=schedule,slot_minutes=a.slot_minutes,uncertainty_model=uncertainty,**extra)
                learned=policy in ("tabular_q","dqn","qr_dqn","no_relay_rise","flood_rise","single_stream_rise")
                if learned:
                    env=make(train,seed)
                    state=env.reset()
                    if policy=="tabular_q":
                        agent=TabularQ(env.n_actions,seed=seed)
                    elif policy=="dqn":
                        agent=DoubleDQN(len(state),env.n_actions,seed=seed)
                    else:
                        cls=MeanQuantile if policy=="qr_dqn" else DistributionalAgent
                        agent=cls(len(state),env.n_actions,quantiles=a.quantiles,seed=seed)
                    for i in range(a.train_episodes):
                        episode(env,agent,"HIGH",max(.05,1-.95*i/max(1,a.train_episodes-1)),
                                True,a.batch_size)
                evaluation=make(test,10000+seed)
                if not learned:
                    agent=Reference(evaluation,"fixed" if policy=="fixed" else "greedy")
                for i in range(a.eval_episodes):
                    row=episode(evaluation,agent,"HIGH")
                    rows.append(dict(row,scenario=scenario,policy=policy,seed=seed,episode=i))
                print(f"{scenario}: seed={seed} policy={policy}",flush=True)
    result=dict(simulation_only=True,energy_units="normalized_incremental",
                config=vars(a),historical_cutoff=cutoff.isoformat() if cutoff else None,
                environment_version="v4_multi_packet" if multi else "v3_single_packet",
                partition_type="external" if a.test_input else "chronological_80_20",
                summary=aggregate(rows),paired_useful_delivery=paired_intervals(rows),results=rows)
    with output.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,allow_nan=False)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True)
    p.add_argument("--test-input",help="Independent holdout CSV; input is development only")
    p.add_argument("--output",default="energy_benchmark.json")
    p.add_argument("--seeds",type=int,default=3)
    p.add_argument("--train-episodes",type=int,default=100)
    p.add_argument("--eval-episodes",type=int,default=20)
    p.add_argument("--steps",type=int,default=40)
    p.add_argument("--quantiles",type=int,default=21)
    p.add_argument("--batch-size",type=int,default=64)
    p.add_argument("--multi-packet",action="store_true",help="Enable V4 plus single-stream ablation")
    p.add_argument("--deadline-minutes",type=float,default=120.)
    p.add_argument("--slot-minutes",type=int,default=15)
    p.add_argument("--energy-budget",type=float,default=40.)
    p.add_argument("--scenarios",nargs="+",choices=list(SCENARIOS),default=list(SCENARIOS))
    run(p.parse_args())
if __name__=="__main__":main()
