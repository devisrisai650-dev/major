"""Offline USGS replay export with explicit availability assumptions."""
import argparse
import csv
from datetime import timedelta
import hashlib
import json
import math
from pathlib import Path
import random
import sqlite3
from floodai.historical_freshness import Observation, HistoricalReplay, timestamp


def read_observations(db, delay_minutes=15, approved_only=True):
    if not math.isfinite(delay_minutes) or delay_minutes < 0:
        raise ValueError("Invalid delay")
    rows = []
    rejected = 0
    for source,series,variable,observed,value,unit,metadata in db.execute(
        "SELECT source,series,variable,observed_at,value,unit,provider_json FROM observations ORDER BY observed_at,source,series"):
        p = json.loads(metadata)
        # Fail closed for unknown approval status in approved-only experiments.
        approval = str(p.get("approval_status","")).strip().lower()
        if (approved_only and approval != "approved") or value is None or not math.isfinite(value):
            rejected += 1
            continue
        t = timestamp(observed)
        rows.append(Observation(source+":"+series,variable,t,
                                t+timedelta(minutes=delay_minutes),value,unit))
    return rows,rejected


def impair(rows, missing=0., seed=42, outage_start=None, outage_end=None):
    if not 0 <= missing <= 1:
        raise ValueError("Missing fraction must be between zero and one")
    if (outage_start is None) != (outage_end is None):
        raise ValueError("Both outage bounds required")
    if outage_start is not None and outage_start >= outage_end:
        raise ValueError("Invalid outage interval")
    rng = random.Random(seed)
    return [r for r in rows if not (outage_start is not None
            and outage_start <= r.observed_at < outage_end)
            and rng.random() >= missing]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--delay-minutes",type=float,default=15)
    p.add_argument("--missing",type=float,default=0)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--outage-start")
    p.add_argument("--outage-end")
    p.add_argument("--include-unapproved",action="store_true")
    a = p.parse_args()
    path = Path(a.db).resolve()
    with sqlite3.connect(path.as_uri()+"?mode=ro",uri=True) as db:
        rows,rejected = read_observations(db,a.delay_minutes,not a.include_unapproved)
    if not rows:
        raise RuntimeError("No accepted observations; inspect database and approval metadata")
    kept = impair(rows,a.missing,a.seed,
                  timestamp(a.outage_start) if a.outage_start else None,
                  timestamp(a.outage_end) if a.outage_end else None)
    out = Path(a.output)
    out.mkdir(parents=True,exist_ok=False)
    csvpath = out/"observations.csv"
    with csvpath.open("w",newline="",encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source","variable","observed_at","available_at","value","unit"])
        for r in kept:
            w.writerow([r.source,r.variable,r.observed_at.isoformat(),r.available_at.isoformat(),r.value,r.unit])
    summary = dict(simulation_only=True,availability_is_assumed=True,
                   accepted=len(rows),quality_rejected=rejected,retained=len(kept),
                   simulated_missing=len(rows)-len(kept),config=vars(a),
                   first_observation=min(r.observed_at for r in rows).isoformat(),
                   last_observation=max(r.observed_at for r in rows).isoformat(),
                   sha256=hashlib.sha256(csvpath.read_bytes()).hexdigest())
    (out/"metadata.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    print(json.dumps(summary,indent=2))

if __name__ == "__main__":
    main()
