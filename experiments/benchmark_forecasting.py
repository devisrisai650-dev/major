"""Evaluate forecasting on historical replay; not operational flood prediction."""
import argparse
from collections import defaultdict
from datetime import timedelta
import json
import math
from pathlib import Path
import random
from floodai.historical_freshness import load_csv
from floodai.freshness_forecaster import FreshnessForecaster
from floodai.fade_forecaster import FADE

METHODS = ("persistence", "linear", "damped", "fade")

def benchmark(rows, missing=.25, seed=42, horizon_minutes=60, methods=METHODS):
    if not 0<=missing<=1 or horizon_minutes<=0:
        raise ValueError("Invalid experiment configuration")
    if not methods or any(m not in METHODS for m in methods):
        raise ValueError("Invalid forecasting methods")
    groups=defaultdict(list)
    for r in rows:
        groups[(r.source,r.variable,r.unit)].append(r)
    results=[]
    for key,series in sorted(groups.items()):
        series=sorted(series,key=lambda r:r.observed_at)
        if len(series)<30 or len({r.observed_at for r in series})!=len(series):
            continue
        rng=random.Random(seed)
        retained=sorted([r for r in series if rng.random()>=missing],key=lambda r:r.available_at)
        retained_set=set(retained)
        split=series[int(.6*len(series))].observed_at
        test=series[int(.8*len(series))].observed_at
        for method in methods:
            print(f"Missing={missing:.0%} | {key[0]} | {key[1]} | {method} | {len(series):,} observations",flush=True)
            f=FADE() if method=="fade" else FreshnessForecaster(method)
            idx=0
            pending=[]
            errors=[]; widths=[]; covered=0; unbounded=0; unavailable=0; targets=0
            for r in series:
                now=r.observed_at-timedelta(minutes=horizon_minutes)
                while idx<len(retained) and retained[idx].available_at<=now:
                    x=retained[idx]; idx+=1
                    f.observe(x.observed_at,x.value,x.available_at,now)
                waiting=[]
                for e,x in pending:
                    if x.available_at<=now:
                        f.calibrate(e,x.observed_at,x.value,x.available_at,now)
                    else:
                        waiting.append((e,x))
                pending=waiting
                if now<split:
                    continue
                e=f.predict(now,r.observed_at)
                if r.observed_at>=test:
                    targets+=1
                    if e is None:
                        unavailable+=1
                    else:
                        errors.append(e.value-r.value)
                        if math.isfinite(e.upper) and math.isfinite(e.lower):
                            widths.append(e.upper-e.lower)
                            covered+=int(e.lower<=r.value<=e.upper)
                        else:
                            unbounded+=1
                # Calibration feedback uses only retained observations.
                if e is not None and r in retained_set:
                    pending.append((e,r))
            n=len(errors)
            print(f"Completed: {n:,} test predictions",flush=True)
            results.append(dict(source=key[0],variable=key[1],unit=key[2],method=method,
                targets=targets,predictions=n,unavailable=unavailable,
                mae=sum(map(abs,errors))/n if n else None,
                rmse=math.sqrt(sum(e*e for e in errors)/n) if n else None,
                finite_interval_coverage=covered/len(widths) if widths else None,
                mean_interval_width=sum(widths)/len(widths) if widths else None,
                unbounded_intervals=unbounded,test_start=test.isoformat()))
    return results

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--horizon-minutes",type=int,default=60)
    p.add_argument("--methods",nargs="+",choices=METHODS,default=list(METHODS))
    a=p.parse_args()
    out=Path(a.output)
    if out.exists():
        p.error(f"Output file already exists: {out}")
    rows=load_csv(a.input)
    if not rows:
        raise ValueError("Empty dataset")
    report=[]
    for missing in (0,.1,.25,.5,.75):
        report.extend(dict(r,missing_fraction=missing) for r in benchmark(rows,missing,a.seed,a.horizon_minutes,a.methods))
    if not report:
        raise ValueError("No eligible series: need at least 30 unique timestamps")
    with out.open("x",encoding="utf-8") as f:
        json.dump(dict(simulation_only=True,config=vars(a),results=report),f,indent=2,allow_nan=False)
    print("Saved",out)

if __name__=="__main__":
    main()
