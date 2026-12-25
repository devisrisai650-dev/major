"""Age-conditioned online convex ensemble for historical replay."""
from dataclasses import dataclass
import math
from floodai.freshness_forecaster import Estimate, FreshnessForecaster

@dataclass(frozen=True)
class FadeEstimate(Estimate):
    persistence: float = 0.
    damped: float = 0.
    age_bucket: int = 0
    damped_weight: float = 0.

class FADE(FreshnessForecaster):
    """Fit a bounded blend by discounted least squares on available feedback.

    Separate instance per series and forecast horizon. Starts at persistence.
    Age-specific estimates fall back to pooled history until sufficient support.
    The ensemble's own past residuals calibrate its prediction interval.
    """
    def __init__(self, tau_seconds=3600, alpha=.1, window=256,
                 forgetting=.98, min_feedback=10):
        super().__init__("damped",tau_seconds,alpha,window)
        if not 0<forgetting<=1 or min_feedback<1:
            raise ValueError("Invalid ensemble configuration")
        self.forgetting=forgetting
        self.min_feedback=min_feedback
        self.stats={k:[0.,0.,0] for k in (-1,0,1,2)}
        self.clock=None

    def _check_clock(self, now):
        if now.tzinfo is None or (self.clock is not None and now<self.clock):
            raise ValueError("Ensemble clock must be monotonic")
    def observe(self, observed_at, value, available_at, now):
        self._check_clock(now)
        accepted=super().observe(observed_at,value,available_at,now)
        self.clock=now
        return accepted

    def _weight(self, bucket):
        a,b,n=self.stats[bucket]
        if n<self.min_feedback or b<=0:
            a,b,n=self.stats[-1]
        return min(1.,max(0.,a/b)) if n>=self.min_feedback and b>0 else 0.

    def predict(self, now, target):
        self._check_clock(now)
        base=super().predict(now,target)
        self.clock=now
        if base is None:
            return None
        t,p,_=self.history[-1]
        age=(now-t).total_seconds()
        bucket=0 if age<=1800 else 1 if age<=7200 else 2
        w=self._weight(bucket)
        value=p+w*(base.value-p)
        rank=math.ceil((len(self.residuals)+1)*(1-self.alpha))
        radius=sorted(self.residuals)[rank-1] if rank<=len(self.residuals) else math.inf
        return FadeEstimate(value,now,target,t,value-radius,value+radius,
                            persistence=p,damped=base.value,age_bucket=bucket,
                            damped_weight=w)

    def calibrate(self, estimate, observed_at, value, available_at, now):
        self._check_clock(now)
        if not isinstance(estimate,FadeEstimate):
            raise TypeError("Expected issued FADE forecast")
        super().calibrate(estimate,observed_at,value,available_at,now)
        d=estimate.damped-estimate.persistence
        error=value-estimate.persistence
        for key in (-1,estimate.age_bucket):
            a,b,n=self.stats[key]
            self.stats[key]=[self.forgetting*a+d*error,
                             self.forgetting*b+d*d,n+1]
        self.clock=now
