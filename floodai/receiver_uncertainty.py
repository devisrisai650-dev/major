"""Empirical receiver-persistence intervals; historical research only.

Fit on development observations, never held-out targets. Temporal dependence
and selective delivery preclude a conditional coverage guarantee.
"""
from collections import defaultdict
from dataclasses import dataclass, replace
import math

from floodai.receiver_information_value import Measurement, ReceiverEstimate, information_value

def key(row):
    return row.source,row.variable,row.unit

def age_bucket(seconds):
    if seconds<=3600:
        return 0
    if seconds<=14400:
        return 1
    return 2

@dataclass(frozen=True)
class ReceiverUncertainty:
    radii: dict
    counts: dict
    alpha: float=.1

    @classmethod
    def fit(cls,rows,alpha=.1,min_pairs=20):
        if not 0<alpha<1 or min_pairs<1:
            raise ValueError("Invalid calibration configuration")
        groups=defaultdict(list)
        for row in rows:
            groups[key(row)].append(row)
        samples=defaultdict(list)
        for k,series in groups.items():
            series.sort(key=lambda r:r.observed_at)
            for i,target in enumerate(series):
                # Fixed lags provide multiple age regimes without quadratic scans.
                for lag in (1,4,16,64):
                    if i<lag:
                        continue
                    past=series[i-lag]
                    age=(target.observed_at-past.observed_at).total_seconds()
                    if age<=0 or past.available_at>target.observed_at:
                        continue
                    samples[k,age_bucket(age)].append(abs(target.value-past.value))
        radii={}
        counts={k:len(v) for k,v in samples.items()}
        for k,values in samples.items():
            rank=math.ceil((len(values)+1)*(1-alpha))
            if len(values)>=min_pairs and rank<=len(values):
                radii[k]=sorted(values)[rank-1]
        return cls(radii,counts,alpha)

    def estimate(self,row,old,received_at):
        """Only form an interval if the receiver knew the prior before target time."""
        if old is None or received_at is None or key(old)!=key(row):
            return None
        age=(row.observed_at-old.observed_at).total_seconds()
        if age<=0 or not old.available_at<=received_at<=row.observed_at:
            return None
        radius=self.radii.get((key(row),age_bucket(age)),math.inf)
        return ReceiverEstimate(repr(key(row)),received_at,row.observed_at,
                                old.value,old.value-radius,old.value+radius)

    def utility(self,row,old,received_at,now,scale,*,uncertainty=True,age_scale_seconds=3600.):
        estimate=self.estimate(row,old,received_at)
        # Unknown interval width contributes no uncertainty bonus.
        unknown=estimate is not None and not math.isfinite(estimate.upper-estimate.lower)
        result=information_value(Measurement(repr(key(row)),row.observed_at,row.available_at,row.value),
            now,old.observed_at if old else None,estimate,value_scale=scale,
            age_scale_seconds=age_scale_seconds,
            weights=(.4,.4,.2) if uncertainty else (.5,.5,0.))
        if result.eligible and estimate is None and old is not None:
            # Compare with the receiver's current known value at decision time.
            # This is an innovation score, not a retrospectively issued forecast.
            innovation=min(1.,abs(row.value-old.value)/scale)
            return replace(result,innovation=innovation,
                           score=result.score+(.4 if uncertainty else .5)*innovation,
                           reason="receiver_innovation_only")
        if unknown:
            return replace(result,score=result.score-(.2*result.uncertainty if uncertainty else 0.),
                           uncertainty=0.,reason="interval_unavailable")
        return result
