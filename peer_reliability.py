"""Synthetic peer-link experiment, not a deployed radio or SHIELD protocol."""
import argparse
import json
from pathlib import Path
import random
import statistics

# Per-hop success when up, common outage onset/recovery, local onset/recovery.
SCENARIOS = {
    "Normal": (.97,.01,.8,.02,.8),
    "Severe": (.72,.12,.35,.12,.45),
    "Extreme": (.45,.25,.2,.3,.3),
    "RIS and relay failure": (.45,.25,.2,.3,.3),
    "Partition": (0.,1.,0.,1.,0.),
}
PATHS = {"Direct": (0,), "RIS": (1,), "Relay": (2,3)}
POLICIES = ("direct","adaptive")

def trace(scenario, slots, seed):
    p,on,off,local_on,local_off=SCENARIOS[scenario]
    rng=random.Random(seed)
    common=False
    up=[True]*4
    rows=[]
    for _ in range(slots):
        common=rng.random()>=off if common else rng.random()<on
        up=[rng.random()>=local_on if x else rng.random()<local_off for x in up]
        allowed=[x and not common for x in up]
        if scenario=="RIS and relay failure":
            allowed[1:]=[False]*3
        # Independent forward/reverse decoding conditional on shared outage state.
        rows.append((tuple(allowed),tuple(rng.random()<p for _ in up),
                     tuple(rng.random()<p for _ in up)))
    return rows

def simulate(rows, policy, deadline=12, budget=12., scenario="Severe"):
    if policy not in POLICIES or deadline<1 or budget<0 or len(rows)<deadline:
        raise ValueError("Invalid simulation configuration")
    p=SCENARIOS[scenario][0]
    delivered=False
    confirmed=False
    energy=0.
    attempts=0
    events=[]
    observed=[True]*4
    paths=list(PATHS) if policy=="adaptive" else ["Direct"]
    if scenario=="RIS and relay failure":
        paths=["Direct"]
    clock=0
    first_delivery=None
    while clock<deadline:
        options=[]
        for name in paths:
            hops=PATHS[name]
            # Each forward and reverse hop consumes a slot and one energy unit.
            cost=2*len(hops)
            if clock+cost<=deadline and energy+cost<=budget:
                score=(p**cost)*(.2+.8*sum(observed[h] for h in hops)/len(hops))/cost
                options.append((score,-len(hops),name))
        if not options:
            break
        _,_,name=max(options)
        hops=PATHS[name]
        attempts+=1
        ok=True
        # Decode-and-forward: relay must receive before forwarding.
        for h in hops:
            up,forward,reverse=rows[clock]
            success=up[h] and forward[h]
            energy+=1
            events.append(dict(slot=clock,path=name,hop=h,direction="data",success=success))
            clock+=1
            observed=list(up)
            if not success:
                ok=False
                break
        if not ok:
            continue
        if not delivered:
            delivered=True
            first_delivery=clock
        # Duplicate retries do not apply the payload twice.
        for h in reversed(hops):
            up,forward,reverse=rows[clock]
            success=up[h] and reverse[h]
            energy+=1
            events.append(dict(slot=clock,path=name,hop=h,direction="ack",success=success))
            clock+=1
            observed=list(up)
            if not success:
                ok=False
                break
        if ok:
            confirmed=True
            break
    return dict(delivered=delivered,confirmed=confirmed,energy=energy,attempts=attempts,
                delivery_slots=first_delivery,confirmation_slots=clock if confirmed else None,
                application_deliveries=int(delivered),events=events,simulation_only=True)

def benchmark(scenario, trials=200, seed=42, deadline=12, budget=12.):
    if trials<1:
        raise ValueError("Trials must be positive")
    rng=random.Random(seed)
    totals={p:[] for p in POLICIES}
    for _ in range(trials):
        rows=trace(scenario,deadline,rng.randrange(2**63))
        for policy in POLICIES:
            totals[policy].append(simulate(rows,policy,deadline,budget,scenario))
    result=[]
    for policy,rs in totals.items():
        delivered=sum(r["delivered"] for r in rs)
        confirmed=sum(r["confirmed"] for r in rs)
        delays=[r["confirmation_slots"] for r in rs if r["confirmed"]]
        result.append(dict(scenario=scenario,policy=policy,trials=trials,seed=seed,
                           delivery=delivered/trials,confirmed=confirmed/trials,
                           deadline_unconfirmed=1-confirmed/trials,
                           energy_per_confirmation=sum(r["energy"] for r in rs)/confirmed if confirmed else None,
                           mean_confirmation_slots=statistics.mean(delays) if delays else None))
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--trials",type=int,default=200)
    p.add_argument("--seeds",type=int,default=10)
    p.add_argument("--deadline",type=int,default=12)
    p.add_argument("--budget",type=float,default=12.)
    p.add_argument("--output",default="peer_results.json")
    a=p.parse_args()
    out=Path(a.output)
    if out.exists(): p.error("Output exists; choose a new filename")
    if a.seeds<1: p.error("Seeds must be positive")
    results=[r for scenario in SCENARIOS for seed in range(a.seeds)
             for r in benchmark(scenario,a.trials,seed,a.deadline,a.budget)]
    with out.open("x",encoding="utf-8") as f:
        json.dump(dict(simulation_only=True,config=vars(a),results=results),f,indent=2)
    print("Saved",out)

if __name__=="__main__":
    main()
