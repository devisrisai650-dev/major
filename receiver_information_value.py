"""Candidate semantic utility for measured updates in simulation.

All times are UTC-compatible aware datetimes. Receiver estimates must refer
to the candidate measurement's observation time, not a different target.
Scales are positive, fixed using development data only.
"""
from dataclasses import dataclass
from datetime import datetime
import math

@dataclass(frozen=True)
class Measurement:
    source: str
    observed_at: datetime
    available_at: datetime
    value: float
    provenance: str = "measured"

@dataclass(frozen=True)
class ReceiverEstimate:
    source: str
    issued_at: datetime
    target_at: datetime
    value: float
    lower: float
    upper: float

@dataclass(frozen=True)
class InformationValue:
    score: float
    age_gain: float
    innovation: float
    uncertainty: float
    eligible: bool
    reason: str

def information_value(packet, now, last_delivered_at, estimate, *,
                      value_scale, age_scale_seconds=3600.,
                      weights=(.4,.4,.2)):
    """Bounded heuristic, not an established flood risk or expected MSE gain."""
    if (not math.isfinite(value_scale) or value_scale<=0
        or not math.isfinite(age_scale_seconds) or age_scale_seconds<=0
        or len(weights)!=3 or any(not math.isfinite(w) or w<0 for w in weights)
        or not math.isclose(sum(weights),1.)):
        raise ValueError("Invalid utility scales or weights")
    times=[packet.observed_at,packet.available_at,now]
    if last_delivered_at is not None:
        times.append(last_delivered_at)
    if any(t.tzinfo is None or t.utcoffset() is None for t in times):
        raise ValueError("Timezone-aware timestamps required")
    if not packet.source or not math.isfinite(packet.value):
        raise ValueError("Invalid measurement")
    if not packet.observed_at<=packet.available_at<=now:
        raise ValueError("Measurement unavailable at decision time")
    if last_delivered_at is not None and last_delivered_at>now:
        raise ValueError("Receiver timestamp in future")
    if packet.provenance!="measured":
        return InformationValue(0.,0.,0.,0.,False,"not_measured")
    if last_delivered_at is not None and packet.observed_at<=last_delivered_at:
        return InformationValue(0.,0.,0.,0.,False,"not_newer")
    age_gain=(1. if last_delivered_at is None else
              min(1.,(packet.observed_at-last_delivered_at).total_seconds()/age_scale_seconds))
    innovation=uncertainty=0.
    if estimate is not None:
        if (any(t.tzinfo is None or t.utcoffset() is None
                for t in (estimate.issued_at,estimate.target_at))
            or estimate.source!=packet.source or estimate.target_at!=packet.observed_at
            or estimate.issued_at>estimate.target_at
            or not math.isfinite(estimate.value)
            or not estimate.lower<=estimate.value<=estimate.upper):
            raise ValueError("Incompatible or noncausal receiver estimate")
        innovation=min(1.,abs(packet.value-estimate.value)/value_scale)
        uncertainty=min(1.,(estimate.upper-estimate.lower)/(2*value_scale))
    score=sum(w*x for w,x in zip(weights,(age_gain,innovation,uncertainty)))
    return InformationValue(score,age_gain,innovation,uncertainty,True,
                            "no_receiver_estimate" if estimate is None else "scored")
