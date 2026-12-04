"""Experimental two-user scalar downlink access model.

All modes use one slot, unit total average power and identical bandwidth.
RIS configuration is supplied upstream. NOMA is non-cooperative here.
Rates are ideal spectral efficiencies, not field packet error estimates.
"""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class AccessAction:
    mode: str
    channel: int
    ris: int
    split: float


def rates(snr_db, mode, split):
    g = np.power(10.0, np.asarray(snr_db, dtype=float) / 10)
    if g.shape != (2,) or not np.isfinite(g).all() or not 0 <= split <= 1:
        raise ValueError("Invalid SNR or split")
    if mode == "OMA":
        return np.array([split, 1-split]) * np.log2(1+g)
    if mode == "NOMA":
        weak = int(np.argmin(g))
        strong = 1-weak
        p = split
        out = np.zeros(2)
        out[weak] = np.log2(1+min(g[weak]*p/(1+g[weak]*(1-p)),
                                  g[strong]*p/(1+g[strong]*(1-p))))
        out[strong] = np.log2(1+g[strong]*(1-p))
        return out
    if mode == "RSMA":
        private = (1-split)/2
        common = np.min(np.log2(1+g*split/(1+g*2*private)))
        return np.log2(1+g*private/(1+g*private)) + common/2
    raise ValueError("Unknown access mode")


def candidates(observation, modes=("OMA", "NOMA", "RSMA")):
    snr = np.asarray(observation["snr_db"])
    available = np.asarray(observation["available"], dtype=bool)
    if snr.ndim != 2 or snr.shape != available.shape or snr.shape[0] < 2:
        raise ValueError("Expected at least two simulated links")
    for c in range(snr.shape[0]):
        second = (c+1) % snr.shape[0]
        for r in range(snr.shape[1]):
            if not (available[c,r] and available[second,r]):
                continue
            for mode in modes:
                for split in (0.2, 0.5, 0.8):
                    yield AccessAction(mode,c,r,split)


def evaluate(observation, action):
    snr = np.asarray(observation["snr_db"])
    available = np.asarray(observation["available"], dtype=bool)
    c, r = action.channel, action.ris
    second = (c+1) % snr.shape[0]
    if not (available[c,r] and available[second,r]):
        return np.zeros(2)
    return rates([snr[c,r],snr[second,r]],action.mode,action.split)


def choose(observation, weights=(2.0,1.0), required=(0.5,0.5),
           modes=("OMA","NOMA","RSMA")):
    """Observed-CSI greedy reference; never accesses hidden true CSI."""
    w, target = np.asarray(weights), np.asarray(required)
    if w.shape != (2,) or target.shape != (2,) or np.any(w < 0) or np.any(target <= 0):
        raise ValueError("Invalid weights or rate requirements")
    best, best_score = None, -np.inf
    for action in candidates(observation,modes):
        rate = evaluate(observation,action)
        score = float(w @ (rate >= target) + 0.01*w @ np.minimum(rate,target))
        if score > best_score:
            best, best_score = action, score
    return best
