"""Experimental primitives; not yet integrated with the FloodAI environment."""
import math
import numpy as np
import torch
from torch import nn

def rsma_rates(gain, common_power, private_power, noise):
    """Scalar downlink superposition model, ideal common-stream SIC.
    Returns common sum-rate and per-user private rates in bit/s/Hz.
    """
    g = np.asarray(gain, dtype=float)
    p = np.asarray(private_power, dtype=float)
    if g.shape != p.shape or g.ndim != 1 or not g.size or np.any(g < 0) or np.any(p < 0) or common_power < 0 or noise <= 0:
        raise ValueError("Invalid gains, powers or noise")
    common = np.log2(1 + g * common_power / (noise + g * p.sum()))
    private = np.log2(1 + g * p / (noise + g * (p.sum() - p)))
    return float(common.min()), private

def conformal_radius(predictions, targets, alpha=0.1):
    """Split conformal absolute residual radius; exchangeability required."""
    p, y = np.asarray(predictions), np.asarray(targets)
    if p.shape != y.shape or not 0 < alpha < 1:
        raise ValueError("Invalid calibration inputs")
    scores = np.sort(np.abs(p-y).ravel())
    if not np.all(np.isfinite(scores)):
        raise ValueError("Nonfinite calibration residuals")
    k = math.ceil((len(scores)+1)*(1-alpha))
    return float(scores[k-1]) if k <= len(scores) else float("inf")

class QuantileNetwork(nn.Module):
    def __init__(self, state_dim, actions, quantiles=51):
        super().__init__()
        self.actions, self.quantiles = actions, quantiles
        self.net = nn.Sequential(nn.Linear(state_dim,128), nn.ReLU(),
                                 nn.Linear(128,128), nn.ReLU(),
                                 nn.Linear(128,actions*quantiles))
    def forward(self, state):
        return self.net(state).reshape(-1,self.actions,self.quantiles)

def quantile_loss(pred, target, kappa=1.0):
    """Pairwise quantile Huber regression for batched selected actions."""
    n = pred.shape[-1]
    tau = (torch.arange(n,device=pred.device,dtype=pred.dtype)+0.5)/n
    error = target.detach().unsqueeze(1)-pred.unsqueeze(2)
    absolute = error.abs()
    huber = torch.where(absolute <= kappa,0.5*error.square(),kappa*(absolute-0.5*kappa))
    return ((tau.view(1,-1,1)-(error.detach()<0).float()).abs()*huber/kappa).mean()

def select_action(quantiles, feasible, urgency, tail=0.1):
    """Semantic-conditioned lower-tail return scoring; None if infeasible."""
    z = np.asarray(quantiles,dtype=float)
    mask = np.asarray(feasible,dtype=bool)
    if z.ndim != 2 or mask.shape != (z.shape[0],) or not 0 < tail <= 1 or not 0 <= urgency <= 1:
        raise ValueError("Invalid action selection inputs")
    if not mask.any():
        return None
    ordered = np.sort(z,axis=1)
    mass = tail*z.shape[1]
    weights = np.clip(mass-np.arange(z.shape[1]),0,1)
    cvar = (ordered*weights).sum(axis=1)/mass
    score = (1-urgency)*z.mean(axis=1)+urgency*cvar
    return int(np.argmax(np.where(mask,score,-np.inf)))
