"""Simulation-only training and held-out evaluation for FLOOD-RISE."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

import numpy as np
import torch

from floodai.distributional_agent import DistributionalAgent
from floodai.flood_rise_environment import FloodRiseEnvironment
from floodai.queued_flood_rise import QueuedFloodRise
from floodai.historical_queued_rise import HistoricalQueuedRise, split_history
from floodai.historical_freshness import load_csv
from floodai.energy_historical_rise import EnergyHistoricalRise
from floodai.receiver_uncertainty import ReceiverUncertainty
from floodai.cooperative_historical_rise import CooperativeHistoricalRise
from floodai.multi_packet_rise import MultiPacketRise, WAIT_REASONS

PRIORITIES = ("LOW", "MEDIUM", "HIGH", "CRITICAL")
MODES = ("OMA", "NOMA", "RSMA", "WAIT", "RELAY_UPLOAD", "RELAY_FORWARD")


def episode(env, agent, priority, epsilon=0.0, train=False, batch_size=64):
    state = env.reset(priority)
    mask = env.mask()
    total = delivered = secondary = 0
    modes = Counter()
    losses = []
    covered_before = env.calibrator.covered
    count_before = env.calibrator.count
    aoi = []
    receiver_coverage = []
    done = False
    while not done:
        action = agent.act(state, mask, env.urgency, epsilon)
        next_state, reward, done, info = env.step(action)
        next_mask = env.mask()
        if train:
            agent.remember(state, action, reward, next_state, done,
                           next_mask, env.urgency)
            loss = agent.train_step(batch_size)
            if loss is not None:
                losses.append(loss)
        total += reward
        delivered += int(info["delivered"])
        secondary += int(info["secondary_delivered"])
        modes[info["mode"]] += 1
        if info.get("mean_aoi_slots") is not None:
            aoi.append(info["mean_aoi_slots"])
        if "receiver_series_fraction" in info:
            receiver_coverage.append(info["receiver_series_fraction"])
        state, mask = next_state, next_mask
    steps = sum(modes.values())
    count = env.calibrator.count - count_before
    queue_metrics = ({**env.scheduler.metrics(),
                      "mean_aoi_slots": float(np.mean(aoi)) if aoi else None}
                     if isinstance(env, QueuedFloodRise) else {})
    if isinstance(env, EnergyHistoricalRise):
        used = env.energy_budget-env.remaining
        queue_metrics.update(energy_used=used,useful_deliveries=env.useful_deliveries,
                             delivered_value=env.delivered_value,
                             energy_per_useful_delivery=used/env.useful_deliveries if env.useful_deliveries else None,
                             receiver_interval_evaluated=env.interval_evaluated,
                             receiver_interval_covered=env.interval_covered)
    if isinstance(env, CooperativeHistoricalRise):
        queue_metrics.update(relay_attempts=env.relay_attempts,relay_uploads=env.relay_uploads,
                             relay_deliveries=env.relay_deliveries,relay_buffered=len(env.buffer))
    if isinstance(env, MultiPacketRise):
        queue_metrics.update(packets_per_slot=env.scheduler.delivered/steps,
            dual_delivered_slots=env.dual_delivered_slots,
            mean_delay_minutes=float(np.mean(env.delay_minutes)) if env.delay_minutes else None,
            mean_aoi_minutes=float(np.mean(aoi))*env.slot.total_seconds()/60 if aoi else None)
        queue_metrics.update({"wait_"+k:env.wait_reasons[k] for k in WAIT_REASONS})
        queue_metrics.update({"slots_"+k:env.diagnostic_slots[k] for k in
            ("observed_feasible","robust_feasible","affordable_feasible","two_payloads_available")})
    if receiver_coverage:
        queue_metrics["mean_receiver_series_fraction"] = float(np.mean(receiver_coverage))
    return dict(priority=priority, steps=steps, reward=total,
                delivery=delivered/steps, secondary_delivery=secondary/steps,
                coverage=(env.calibrator.covered-covered_before)/count if count else None,
                loss=float(np.mean(losses)) if losses else None,
                **{mode.lower(): modes[mode] for mode in MODES}, **queue_metrics)


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(args):
    if min(args.episodes, args.eval_episodes, args.steps, args.batch_size,
           args.quantiles) < 1 or args.seed < 0 or args.eval_seed < 0:
        raise ValueError("Positive sizes and nonnegative seeds required")
    if args.seed == args.eval_seed:
        raise ValueError("Training and evaluation seeds must differ")
    torch.set_num_threads(args.threads)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    context = {"rain_mm": args.rain_mm}
    historical = bool(args.historical_csv)
    queued = args.queued or historical
    if args.energy_budget is not None and not historical:
        raise ValueError("--energy-budget requires --historical-csv")
    multi_packet=getattr(args,"multi_packet",False)
    if multi_packet:
        args.cooperative=True
    if args.cooperative and args.energy_budget is None:
        raise ValueError("--cooperative requires historical data and an energy budget")
    factory = (MultiPacketRise if multi_packet else CooperativeHistoricalRise if args.cooperative else EnergyHistoricalRise if historical and args.energy_budget is not None
               else HistoricalQueuedRise if historical else QueuedFloodRise if queued else FloodRiseEnvironment)
    extra = dict(arrival_rate=args.arrival_rate, coefficients=args.coefficients) if queued else {}
    if args.energy_budget is not None:
        extra.update(energy_budget=args.energy_budget,energy_weight=args.energy_weight)
    if multi_packet:
        extra.update(deadline_minutes=args.deadline_minutes)
    train_extra, eval_extra = dict(extra), dict(extra)
    if historical:
        train_rows, test_rows, scales, cutoff = split_history(load_csv(args.historical_csv))
        train_extra.update(rows=train_rows,value_scales=scales,slot_minutes=args.slot_minutes)
        eval_extra.update(rows=test_rows,value_scales=scales,slot_minutes=args.slot_minutes)
        if args.energy_budget is not None:
            model=ReceiverUncertainty.fit(train_rows)
            train_extra["uncertainty_model"]=eval_extra["uncertainty_model"]=model
    env = factory(seed=args.seed, max_steps=args.steps, channel_context=context, **train_extra)
    state = env.reset("HIGH")
    agent = DistributionalAgent(len(state), env.n_actions,
                                quantiles=args.quantiles, seed=args.seed)
    rows = []
    for i in range(args.episodes):
        epsilon = max(0.05, 1.0 - 0.95*i/max(1, args.episodes-1))
        row = episode(env, agent, PRIORITIES[i % 4], epsilon, True, args.batch_size)
        rows.append(dict(episode=i+1, epsilon=epsilon, **row))
        if (i+1) % 10 == 0 or i+1 == args.episodes:
            print(f"Episode {i+1}: reward={row['reward']:.2f}, delivery={row['delivery']:.3f}")
    write_csv(output/"training.csv", rows)
    torch.save({"model":agent.online.state_dict(), "target":agent.target.state_dict(),
                "optimizer":agent.optimizer.state_dict(), "updates":agent.updates,
                "state_dim":len(state), "actions":env.n_actions,
                "quantiles":args.quantiles}, output/"model.pt")
    # Fresh simulator and calibration state; online calibration continues,
    # but network weights and replay memory are not updated during evaluation.
    evaluation = factory(seed=args.eval_seed, max_steps=args.steps,
                         channel_context=context, **eval_extra)
    heldout = [dict(episode=i+1, **episode(evaluation, agent, PRIORITIES[i % 4]))
               for i in range(args.eval_episodes)]
    write_csv(output/"evaluation.csv", heldout)
    summary = {"simulation_only":True, "config":vars(args),
               "training_updates":agent.updates,
               "evaluation_delivery":float(np.mean([r["delivery"] for r in heldout])),
               "evaluation_coverage":float(np.mean([r["coverage"] for r in heldout])),
               "evaluation_mode_counts":{m:sum(r[m.lower()] for r in heldout) for m in MODES}}
    if historical:
        summary["historical_cutoff"] = cutoff.isoformat()
        summary["historical_train_rows"] = len(train_rows)
        summary["historical_test_rows"] = len(test_rows)
        summary["receiver_series_fraction"] = float(np.mean([r["mean_receiver_series_fraction"] for r in heldout]))
    if queued:
        totals = {k:sum(r[k] for r in heldout) for k in ("arrivals","delivered","expired","dropped","pending")}
        summary["queue_totals"] = totals
        summary["packet_delivery_ratio"] = totals["delivered"]/max(1,totals["arrivals"])
        summary["deadline_expiration_ratio"] = totals["expired"]/max(1,totals["arrivals"])
    if args.energy_budget is not None:
        energy=sum(r["energy_used"] for r in heldout)
        useful=sum(r["useful_deliveries"] for r in heldout)
        evaluated=sum(r["receiver_interval_evaluated"] for r in heldout)
        covered=sum(r["receiver_interval_covered"] for r in heldout)
        summary.update(receiver_interval_evaluated=evaluated,receiver_interval_covered=covered,
                       receiver_interval_coverage=covered/evaluated if evaluated else None,
                       energy_units="normalized_incremental",evaluation_energy_used=energy,
                       evaluation_useful_deliveries=useful,
                       energy_per_useful_delivery=energy/useful if useful else None,
                       evaluation_delivered_value=sum(r["delivered_value"] for r in heldout))
    if multi_packet:
        summary.update(environment_version="v4_multi_packet",
            evaluation_packets_per_slot=sum(r["delivered"] for r in heldout)/sum(r["steps"] for r in heldout),
            dual_delivered_slots=sum(r["dual_delivered_slots"] for r in heldout),
            wait_reasons={k:sum(r["wait_"+k] for r in heldout) for k in WAIT_REASONS})
    if args.cooperative:
        summary["relay_totals"]={k:sum(r[k] for r in heldout) for k in ("relay_attempts","relay_uploads","relay_deliveries")}
    (output/"summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    print(json.dumps(summary,indent=2))
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--episodes",type=int,default=200)
    p.add_argument("--eval-episodes",type=int,default=40)
    p.add_argument("--steps",type=int,default=40)
    p.add_argument("--batch-size",type=int,default=64)
    p.add_argument("--quantiles",type=int,default=51)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--eval-seed",type=int,default=10042)
    p.add_argument("--rain-mm",type=float,default=10.0)
    p.add_argument("--threads",type=int,default=1)
    p.add_argument("--queued",action="store_true")
    p.add_argument("--historical-csv",help="Historical replay CSV; enables measured packet arrivals")
    p.add_argument("--energy-budget",type=float,default=None,help="Normalized incremental energy budget per episode")
    p.add_argument("--multi-packet",action="store_true",help="Enable dual-stream historical payload scheduling")
    p.add_argument("--deadline-minutes",type=float,default=120.)
    p.add_argument("--cooperative",action="store_true",help="Enable simulated two-hop relay actions")
    p.add_argument("--energy-weight",type=float,default=.15)
    p.add_argument("--slot-minutes",type=int,default=15)
    p.add_argument("--arrival-rate",type=float,default=1.2)
    p.add_argument("--coefficients",type=float,nargs=3,default=[.4,.3,.3])
    p.add_argument("--output",default="outputs/flood_rise_run")
    run(p.parse_args())


if __name__ == "__main__":
    main()
