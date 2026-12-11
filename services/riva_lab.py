"""Authenticated, bounded research visualization over the frozen RIVA core."""
from collections import Counter
from datetime import timedelta
from pathlib import Path
from threading import Lock
import hashlib
import json
import logging
import math
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel, Field

from services.auth_service import get_user_from_request, require_user
from services.json_safe import to_json_safe

ROOT = Path(__file__).resolve().parents[1]
router = APIRouter(tags=["riva-lab"])
LOCK = Lock()
PRIMARY = "riva_slot_v3_no_lookahead"
POLICIES = (PRIMARY, "riva_slot_v3", "greedy_v3")
DATASETS = {
    "reference": "datasets/reference/observations.csv",
    "external": "datasets/external_08168500/observations.csv",
}
REPORTS = {
    "reference40": "riva_validation_v3.json",
    "reference10": "riva_energy_10.json",
    "reference20": "riva_energy_20.json",
    "external20": "riva_external_validation.json",
}
SCENARIO_NAMES = ("normal", "severe", "extreme", "partition")


class LabRequest(BaseModel):
    dataset: Literal["reference", "external"] = "reference"
    scenario: Literal["normal", "severe", "extreme", "partition"] = "severe"
    policy: Literal["riva_slot_v3_no_lookahead", "riva_slot_v3", "greedy_v3"] = PRIMARY
    budget: Literal[10, 20, 40] = 20
    seed: int = Field(default=10000, ge=0, le=2147483647)
    warmup_episodes: int = Field(default=0, ge=0, le=4)


@router.get("/riva-lab", include_in_schema=False)
def lab_page(request: Request):
    if not get_user_from_request(request):
        return RedirectResponse("/login", status_code=303)
    return FileResponse(ROOT / "web" / "riva-lab.html")


@router.get("/api/riva/options", dependencies=[Depends(require_user)])
def options():
    return dict(simulation_only=True, primary_policy=PRIMARY,
                datasets={k: (ROOT / v).is_file() for k,v in DATASETS.items()},
                reports={k: (ROOT / v).is_file() for k,v in REPORTS.items()},
                policies=POLICIES, scenarios=SCENARIO_NAMES,
                core_commit="855467198e298d8cb12759bc00de3f73db511b5a")


def packet_view(env, packet, candidate):
    if packet is None:
        return None
    row = env.payload[packet.packet_id]
    return dict(id=packet.packet_id, series=row.source, variable=row.variable,
                value=row.value, unit=row.unit, observed_at=row.observed_at.isoformat(),
                deadline_minutes=(packet.deadline-env.clock)*15,
                ranking_score=env.utility(packet) if candidate else env.score(packet))


def simulate(a: LabRequest):
    # Imports are deferred so existing live API startup stays unchanged.
    from historical_freshness import load_csv
    from historical_queued_rise import split_history, external_history
    from receiver_uncertainty import ReceiverUncertainty
    from benchmark_energy_rise import SCENARIOS
    from riva_radio_environment import RivaRadioEnvironment, RadioGreedy
    from riva_slot_policy import RivaSlotPolicy

    ref = ROOT / DATASETS["reference"]
    selected = ROOT / DATASETS[a.dataset]
    if not ref.is_file() or not selected.is_file():
        raise FileNotFoundError("Selected historical CSV is not available")
    data = load_csv(ref)
    train, test, scales, cutoff = (split_history(data) if a.dataset=="reference"
                                   else external_history(data, load_csv(selected)))
    candidate = a.policy != "greedy_v3"
    env = RivaRadioEnvironment(test, scales, seed=a.seed, max_steps=20,
        slot_minutes=15, deadline_minutes=120, energy_budget=a.budget,
        channel_context=SCENARIOS[a.scenario], scheduler_policy="receiver",
        uncertainty_model=ReceiverUncertainty.fit(train), relay_enabled=True,
        dual_stream=True, riva_ranking=candidate, error_aware=True,
        single_link=True, link_calibration=True)
    agent = (RivaSlotPolicy(env, energy_price=.025, lookahead=a.policy=="riva_slot_v3")
             if candidate else RadioGreedy(env))

    # Identical environment/policy lifecycle to the benchmark. Calibration
    # persists between episodes; queue and feedback reset. No parameter tuning.
    for _ in range(a.warmup_episodes):
        state = env.reset("HIGH")
        done = False
        while not done:
            action = agent.act(state,env.mask(),env.urgency,0.)
            state,_,done,_ = env.step(action)

    state = env.reset("HIGH")
    start = env.start.isoformat()
    trace = []
    modes = Counter()
    done = False
    while not done:
        raw, robust, mask = env._masks()
        action = int(agent.act(state,mask,env.urgency,0.))
        direct = action < len(env.actions)
        single = direct and action >= env.legacy_direct_actions
        radio = env.actions[action] if direct else None
        before = dict(
            slot=env.clock+1,
            time=(env.start+env.slot*env.clock).isoformat(),
            queue_before=len(env.scheduler.queue),
            buffer_before=len(env.buffer),
            energy_before=env.remaining,
            observed_snr_db=env.obs["snr_db"].copy(),
            observed_available=env.obs["available"].copy(),
            channel_margin_db=env.link_calibrator.radii(),
            relay_observed=env.relay_observed.copy(),
            raw_actions=int(raw.sum())-1,
            robust_actions=int(robust.sum())-1,
            affordable_actions=int(mask.sum())-1,
            primary=packet_view(env,env.packet,candidate),
            secondary=packet_view(env,env.second,candidate),
            upload=packet_view(env,env.upload_packet,candidate),
            forward=packet_view(env,env.forward_packet,candidate),
            action_id=action,
            action_kind=("single" if single else "direct" if direct else
                "upload" if action==env.upload else "forward" if action==env.forward else "wait"),
            access=(dict(mode=radio.mode,channel=radio.channel,ris=radio.ris,split=radio.split,
                         conservative_rates=env.robust_rates()[action].tolist()) if direct else None),
        )
        if action==env.wait:
            before["wait_reason"]=("empty" if env.packet is None else
                "partition" if env.outage==1. and env.recovery==0. else
                "observed_link_or_rate" if raw.sum()==1 else
                "uncertainty_mask" if robust.sum()==1 else
                "energy_budget" if mask.sum()==1 else "policy_wait")
        state, reward, done, info = env.step(action)
        modes[info["mode"]]+=1
        m=env.reconstruction_metrics()
        receivers=[dict(series=k[0],variable=k[1],unit=k[2],value=r.value,
                        observed_at=r.observed_at.isoformat())
                   for k,r in sorted(env.receiver.items())]
        before.update(mode=info["mode"],delivered=info["delivered_count"],
            total_delivered=env.scheduler.delivered,useful=env.useful_deliveries,
            arrivals=env.scheduler.arrivals,expired=env.scheduler.expired,
            dropped=env.scheduler.dropped,pending=len(env.scheduler.queue),
            buffer_after=len(env.buffer),energy_cost=info["energy_cost"],
            energy_remaining=info["energy_remaining"],reward=reward,
            aoi_minutes=(None if info["mean_aoi_slots"] is None else info["mean_aoi_slots"]*15),
            receiver_fraction=info["receiver_series_fraction"],receiver=receivers,
            reconstruction_loss=m["reconstruction_loss_sum"]/m["reconstruction_targets"]
                if m["reconstruction_targets"] else None)
        trace.append(to_json_safe(before))
    last=trace[-1]
    used=a.budget-env.remaining
    defined_aoi=[r["aoi_minutes"] for r in trace if r["aoi_minutes"] is not None]
    return to_json_safe(dict(simulation_only=True,policy=a.policy,dataset=a.dataset,
        scenario=a.scenario,seed=a.seed,budget=a.budget,warmup_episodes=a.warmup_episodes,
        replay_start=start,slot_minutes=15,deadline_minutes=120,energy_units="normalized_incremental",
        dataset_sha256=hashlib.sha256(selected.read_bytes()).hexdigest(),
        reference_sha256=hashlib.sha256(ref.read_bytes()).hexdigest(),
        summary=dict(arrivals=last["arrivals"],delivered=last["total_delivered"],
            useful=last["useful"],expired=last["expired"],dropped=last["dropped"],
            pending=last["pending"],useful_ratio=last["useful"]/last["arrivals"] if last["arrivals"] else None,
            energy_used=used,energy_per_useful=used/last["useful"] if last["useful"] else None,
            reconstruction_loss=last["reconstruction_loss"],
            mean_aoi_minutes=sum(defined_aoi)/len(defined_aoi) if defined_aoi else None,
            mean_delay_minutes=sum(env.delay_minutes)/len(env.delay_minutes) if env.delay_minutes else None,
            modes=dict(modes),radio_diagnostics=dict(env.radio_stats)),trace=trace))


@router.post("/api/riva/run", dependencies=[Depends(require_user)])
def run_lab(a: LabRequest):
    if not LOCK.acquire(blocking=False):
        raise HTTPException(429,"Another research simulation is running. Retry when it finishes.")
    try:
        return simulate(a)
    except FileNotFoundError:
        raise HTTPException(503,"Historical dataset missing. Prepare the selected replay CSV first.")
    except (ValueError, OSError):
        logging.getLogger(__name__).exception("RIVA lab dataset or simulation error")
        raise HTTPException(422,"Historical data or simulation configuration is invalid. Check server logs.")
    finally:
        LOCK.release()


@router.get("/api/riva/benchmarks/{report_id}", dependencies=[Depends(require_user)])
def benchmark_report(report_id: str):
    if report_id not in REPORTS:
        raise HTTPException(404,"Unknown benchmark")
    path=ROOT/REPORTS[report_id]
    if not path.is_file():
        raise HTTPException(404,"Recorded result is not available locally. No synthetic replacement is provided.")
    try:
        if path.stat().st_size>64*1024*1024:
            raise ValueError("Report exceeds size limit")
        raw=path.read_bytes()
        report=json.loads(raw)
        config=report["config"]
        expected_budget={"reference10":10,"reference20":20,"reference40":40,"external20":20}[report_id]
        expected_partition="external" if report_id=="external20" else "chronological_80_20"
        if (report.get("simulation_only") is not True or
            report.get("algorithm")!="RIVA_radio_candidate_v3_comparison" or
            config["energy_budget"]!=expected_budget or config["steps"]!=20 or
            report.get("partition_type")!=expected_partition):
            raise ValueError("Unexpected benchmark configuration")
        fields=("scenario","policy","episodes","arrivals","useful_delivery_ratio",
                "energy_per_useful_delivery","reconstruction_loss","missing_fraction",
                "mean_delay_minutes","mean_aoi_minutes")
        rows=[{k:r[k] for k in fields} for r in report["summary"] if r["policy"] in POLICIES]
        if not rows:
            raise ValueError("Missing comparison rows")
        return to_json_safe(dict(simulation_only=True,report=report_id,filename=path.name,
            sha256=hashlib.sha256(raw).hexdigest(),partition_type=expected_partition,
            seeds=config["seeds"],eval_episodes=config["eval_episodes"],
            energy_budget=expected_budget,summary=rows))
    except (OSError,ValueError,KeyError,TypeError):
        raise HTTPException(422,"Recorded benchmark could not be validated")
