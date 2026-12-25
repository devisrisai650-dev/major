"""Offline historical replay; never represents current flood conditions."""
from dataclasses import dataclass
from datetime import datetime, timezone
import csv
import math


def timestamp(value):
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("Explicit timezone required")
    return t.astimezone(timezone.utc)


@dataclass(frozen=True)
class Observation:
    source: str
    variable: str
    observed_at: datetime
    available_at: datetime
    value: float
    unit: str

    def __post_init__(self):
        if (self.observed_at.tzinfo is None or self.available_at.tzinfo is None
                or self.available_at < self.observed_at or not math.isfinite(self.value)
                or not all((self.source,self.variable,self.unit))):
            raise ValueError("Invalid observation")


def load_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [Observation(r["source"],r["variable"],timestamp(r["observed_at"]),
                            timestamp(r["available_at"]),float(r["value"]),r["unit"])
                for r in csv.DictReader(f)]


class HistoricalReplay:
    def __init__(self, observations):
        self.rows = sorted(observations,key=lambda r:r.available_at)
        self.index = 0
        self.latest = {}
        self.clock = None

    def advance(self, now):
        if now.tzinfo is None or (self.clock is not None and now < self.clock):
            raise ValueError("Replay clock must be timezone-aware and monotonic")
        self.clock = now
        released = []
        while self.index < len(self.rows) and self.rows[self.index].available_at <= now:
            r = self.rows[self.index]
            self.index += 1
            key = (r.source,r.variable,r.unit)
            old = self.latest.get(key)
            if old is None or r.observed_at >= old.observed_at:
                self.latest[key] = r
            released.append(r)
        return released

    def snapshot(self, source, variable, unit, tau_seconds=3600, max_age_seconds=7200):
        if self.clock is None:
            raise ValueError("Advance replay first")
        if not math.isfinite(tau_seconds) or tau_seconds <= 0 or not math.isfinite(max_age_seconds) or max_age_seconds < 0:
            raise ValueError("Invalid freshness thresholds")
        r = self.latest.get((source,variable,unit))
        base = {"simulation_only":True,"provenance":"historical_replay",
                "replay_time":self.clock.isoformat()}
        if r is None:
            return dict(base,status="MISSING",value=None,age_seconds=None,freshness=None)
        age = (self.clock-r.observed_at).total_seconds()
        return dict(base,status="STALE" if age > max_age_seconds else "FRESH_IN_REPLAY",
                    value=r.value,unit=r.unit,observed_at=r.observed_at.isoformat(),
                    available_at=r.available_at.isoformat(),age_seconds=age,
                    freshness=math.exp(-age/tau_seconds))
