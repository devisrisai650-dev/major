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
    # Full-slot OMA explicitly assigns all resources to one stream.
    # Legacy actions use interior splits and retain the two-link requirement.
    if action.mode=="OMA" and action.split in (0.,1.):
        j=0 if action.split==1. else 1
        link=c if j==0 else second
        out=np.zeros(2)
        if available[link,r]:out[j]=np.log2(1+10**(snr[link,r]/10))
        return out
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


def evaluate_many(observation, actions):
    """Vectorized equivalent of evaluate() for the same direct access actions."""
    if not actions:
        return np.empty((0,2),dtype=float)
    snr=np.asarray(observation["snr_db"],dtype=float)
    available=np.asarray(observation["available"],dtype=bool)
    channels=np.array([a.channel for a in actions],dtype=int)
    ris=np.array([a.ris for a in actions],dtype=int)
    split=np.array([a.split for a in actions],dtype=float)
    modes=np.array([a.mode for a in actions])
    second=(channels+1)%snr.shape[0]
    first=available[channels,ris]
    other=available[second,ris]
    single_first=(modes=="OMA")&(split==1.)
    single_second=(modes=="OMA")&(split==0.)
    valid=np.where(single_first,first,np.where(single_second,other,first&other))
    g=np.power(10.,np.column_stack((snr[channels,ris],snr[second,ris]))/10.)
    if (not np.isfinite(g[valid]).all() or not np.isfinite(split[valid]).all()
            or np.any((split[valid]<0)|(split[valid]>1))):
        raise ValueError("Invalid SNR or split")
    out=np.zeros_like(g)
    oma=(modes=="OMA")&valid
    out[oma]=np.column_stack((split[oma],1-split[oma]))*np.log2(1+g[oma])
    noma=(modes=="NOMA")&valid
    i=np.flatnonzero(noma)
    weak=np.argmin(g[i],axis=1)
    strong=1-weak
    gw,gs=g[i,weak],g[i,strong]
    p=split[i]
    out[i,weak]=np.log2(1+np.minimum(gw*p/(1+gw*(1-p)),gs*p/(1+gs*(1-p))))
    out[i,strong]=np.log2(1+gs*(1-p))
    rsma=(modes=="RSMA")&valid
    h=g[rsma]
    p=split[rsma,None]
    private=(1-p)/2
    common=np.min(np.log2(1+h*p/(1+h*2*private)),axis=1)
    out[rsma]=np.log2(1+h*private/(1+h*private))+common[:,None]/2
    if np.any(valid&~np.isin(modes,["OMA","NOMA","RSMA"])):
        raise ValueError("Unknown access mode")
    return out
