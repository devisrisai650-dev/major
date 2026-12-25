"""Offline forecasting primitives; estimates never replace measured timestamps."""
from dataclasses import dataclass
from datetime import datetime
import math
from collections import deque

@dataclass(frozen=True)
class Estimate:
    value: float
    issued_at: datetime
    target_at: datetime
    last_observed_at: datetime
    lower: float
    upper: float
    provenance: str = "estimated"

class FreshnessForecaster:
    def __init__(self, method="damped", tau_seconds=3600, alpha=.1, window=256):
        if method not in ("persistence","linear","damped") or not math.isfinite(tau_seconds) or tau_seconds<=0 or not 0<alpha<1 or window<1:
            raise ValueError("Invalid forecasting configuration")
        self.method=method
        self.tau=tau_seconds
        self.alpha=alpha
        self.history=[]
        self.residuals=deque(maxlen=window)

    def observe(self, observed_at, value, available_at, now):
        if any(t.tzinfo is None for t in (observed_at,available_at,now)) or not observed_at<=available_at<=now or not math.isfinite(value):
            raise ValueError("Observation not causally available")
        if self.history and observed_at<=self.history[-1][0]:
            return False
        self.history.append((observed_at,float(value),available_at))
        self.history=self.history[-2:]
        return True

    def predict(self, now, target):
        if now.tzinfo is None or target.tzinfo is None or target<now:
            raise ValueError("Invalid forecast timestamps")
        if not self.history:
            return None
        t,y,available=self.history[-1]
        if available>now:
            raise ValueError("Future observation leakage")
        age=(target-t).total_seconds()
        value=y
        if self.method!="persistence" and len(self.history)==2:
            t0,y0,_=self.history[0]
            slope=(y-y0)/(t-t0).total_seconds()
            horizon=age if self.method=="linear" else self.tau*(-math.expm1(-age/self.tau))
            value+=slope*horizon
        rank=math.ceil((len(self.residuals)+1)*(1-self.alpha))
        radius=sorted(self.residuals)[rank-1] if rank<=len(self.residuals) else math.inf
        return Estimate(value,now,target,t,value-radius,value+radius)

    def calibrate(self, estimate, observed_at, value, available_at, now):
        if estimate.target_at!=observed_at or not estimate.issued_at<=observed_at<=available_at<=now or not math.isfinite(value):
            raise ValueError("Invalid forecast feedback")
        self.residuals.append(abs(value-estimate.value))
