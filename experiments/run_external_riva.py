"""Run the frozen RIVA external-station experiment without overwriting results.

This is orchestration and validation only; no policy or simulator changes.
Run from the repository root using the existing Python environment.
"""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
from collections import Counter
from datetime import timedelta

from floodai.historical_freshness import load_csv, timestamp

REFERENCE = Path("datasets/reference/observations.csv")
EXTERNAL = Path("datasets/external_08168500")
DATABASE = Path("usgs_external_08168500.sqlite")
OUTPUT = Path("riva_external_validation.json")
SITE = "USGS-08168500"
START = "2025-07-01T00:00:00Z"
END = "2025-07-15T00:00:00Z"
SCENARIOS = ("normal", "severe", "extreme")
POLICIES = ("riva_slot_v3", "riva_slot_v3_no_lookahead", "greedy_v3")
SEEDS, EPISODES, STEPS, BUDGET = 5, 10, 20, 20


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(*args):
    subprocess.run([sys.executable, *map(str,args)], check=True)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect_data():
    csvpath = EXTERNAL / "observations.csv"
    meta = json.loads((EXTERNAL / "metadata.json").read_text(encoding="utf-8"))
    require(meta["sha256"] == digest(csvpath), "External CSV hash mismatch")
    config = meta["config"]
    require(meta.get("availability_is_assumed") is True, "Missing replay availability assumption")
    require(config.get("include_unapproved") is False and config.get("missing") == 0
            and config.get("outage_start") is None and config.get("outage_end") is None
            and config.get("delay_minutes") == 15, "Unexpected external replay settings")
    rows = load_csv(csvpath)
    require(len(rows) == meta["retained"] and len(rows) > 0, "Invalid replay count")
    keys = Counter((r.source,r.variable,r.unit) for r in rows)
    require(all(r.source.startswith(SITE+":") for r in rows), "Unexpected station")
    require(set((v,u) for _,v,u in keys) == {("discharge","m3/s"),("gauge_height","m")},
            "Expected discharge and gauge height")
    require(len(keys) == 2, "Multiple time series detected; inspect provenance before testing")
    require(all(timestamp(START) <= r.observed_at <= timestamp(END)
            and r.available_at-r.observed_at == timedelta(minutes=15) for r in rows),
            "Unexpected observation timestamps or assumed delay")
    require(len({(r.source,r.variable,r.unit,r.observed_at) for r in rows}) == len(rows),
            "Duplicate observations")
    spans = []
    for k,n in sorted(keys.items()):
        times = sorted(r.available_at for r in rows if (r.source,r.variable,r.unit)==k)
        require(times[-1]-times[0] >= timedelta(minutes=15*STEPS), "Series too short")
        spans.append(dict(source=k[0],variable=k[1],unit=k[2],records=n,
            first=times[0].isoformat(),last=times[-1].isoformat(),
            max_gap_minutes=max((b-a).total_seconds()/60 for a,b in zip(times,times[1:]))))
    print(json.dumps(dict(external_station=SITE,records=len(rows),series=spans,
        external_sha256=digest(csvpath),reference_sha256=digest(REFERENCE)),indent=2))


def inspect_result():
    report=json.loads(OUTPUT.read_text(encoding="utf-8"))
    cfg=report["config"]
    require(report.get("simulation_only") is True and report["partition_type"]=="external"
            and report["algorithm"]=="RIVA_radio_candidate_v3_comparison", "Unexpected benchmark type")
    require(Path(cfg["input"]).resolve()==REFERENCE.resolve()
            and Path(cfg["test_input"]).resolve()==(EXTERNAL/"observations.csv").resolve(),
            "Unexpected input paths")
    require((cfg["seeds"],cfg["eval_episodes"],cfg["steps"],cfg["energy_budget"],
             cfg["slot_minutes"],cfg["deadline_minutes"],cfg["energy_price"])
            ==(SEEDS,EPISODES,STEPS,BUDGET,15,120,.025), "Unexpected benchmark parameters")
    require(Counter(cfg["policies"])==Counter(POLICIES)
            and Counter(cfg["scenarios"])==Counter(SCENARIOS), "Unexpected policy/scenario list")
    rows=report["results"]
    identities=Counter((r["scenario"],r["policy"],r["seed"],r["episode"]) for r in rows)
    expected=Counter((s,p,k,e) for s in SCENARIOS for p in POLICIES
                     for k in range(SEEDS) for e in range(EPISODES))
    require(identities==expected,"Missing, duplicated or unexpected episode records")
    for r in rows:
        require(r["steps"]==STEPS,"Unexpected slot count")
        require(r["arrivals"]==sum(r[k] for k in ("delivered","expired","dropped","pending")),
                "Packet accounting mismatch")
        require(math.isfinite(r["energy_used"]) and -1e-8<=r["energy_used"]<=BUDGET+1e-8,
                "Energy budget violation")
        require(0<=r["useful_deliveries"]<=r["delivered"],"Useful delivery count mismatch")
    print(json.dumps(dict(status="RESULT_CHECKS_PASSED",episodes=len(rows),
        slots=sum(r["steps"] for r in rows),output=str(OUTPUT),
        sha256=digest(OUTPUT)),indent=2))
    print("Upload the existing benchmark JSON. Checks are not a full simulator certification.")


def main():
    if OUTPUT.exists():
        print("Existing result found; checking it instead of rerunning.")
        inspect_result()
        if (EXTERNAL/"observations.csv").exists() and REFERENCE.exists():
            inspect_data()
        print("Existing result has no embedded input hash; present-day CSV hashes alone do not prove its original provenance.")
        return
    require(REFERENCE.is_file(),"Run from repository root with the reference CSV present")
    if not (EXTERNAL/"observations.csv").exists():
        require(not EXTERNAL.exists(),"External folder exists without CSV; inspect it before retrying")
        run("-m","experiments.usgs_continuous","--site","08168500","--start",START,"--end",END,"--db",DATABASE)
        run("-m","experiments.usgs_replay","--db",DATABASE,"--output",EXTERNAL)
    inspect_data()
    run("-m","experiments.benchmark_riva","--input",REFERENCE,"--test-input",EXTERNAL/"observations.csv",
        "--scenarios",*SCENARIOS,"--seeds",SEEDS,"--eval-episodes",EPISODES,
        "--steps",STEPS,"--energy-budget",BUDGET,"--policies",*POLICIES,"--output",OUTPUT)
    inspect_result()


if __name__=="__main__":
    main()
