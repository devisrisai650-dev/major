"""Experimental FLOOD-RISE environment using existing channel dynamics."""
import numpy as np

from floodai.adaptive_access import AccessAction, evaluate, evaluate_many
from floodai.adaptive_conformal import AdaptiveConformal
from floodai.ris_environment import RISEnvironment, PRIORITY_WEIGHT


class FloodRiseEnvironment:
    def __init__(self, seed=0, max_steps=80, channel_context=None,
                 conformal=True):
        self.base = RISEnvironment(seed=seed, max_steps=max_steps,
                                   channel_context=channel_context)
        self.conformal = conformal
        self.calibrator = AdaptiveConformal()
        self.actions = [AccessAction(mode,c,r,p)
                        for mode in ("OMA","NOMA","RSMA")
                        for c in range(self.base.n_channels)
                        for r in range(self.base.n_ris_configs)
                        for p in (0.2,0.5,0.8)]
        self.wait = len(self.actions)
        self.n_actions = self.wait+1
        self.required = np.array([0.5,0.5])
        self.obs = None

    def reset(self, priority=None):
        self.obs = self.base.reset(priority)
        return self.state()

    @property
    def urgency(self):
        return (PRIORITY_WEIGHT[self.base.priority]-1)/3

    def state(self):
        snr = self.obs["snr_db"]
        radius = self.calibrator.radius() if self.conformal else 0.0
        bounded = min(radius,60.0)
        return np.concatenate([np.clip(snr.ravel()/30,-10,10),
                               self.obs["available"].ravel().astype(float),
                               [bounded/30,self.urgency,
                                self.base.current_ris/max(1,self.base.n_ris_configs-1)]
                               ]).astype(np.float32)

    def mask(self):
        mask = np.zeros(self.n_actions,dtype=bool)
        radius = self.calibrator.radius() if self.conformal else 0.0
        if np.isfinite(radius):
            conservative = dict(self.obs)
            conservative["snr_db"] = self.obs["snr_db"]-radius
            rates = evaluate_many(conservative,self.actions)
            mask[:len(self.actions)] = rates[:,0] >= self.required[0]
        mask[self.wait] = True
        return mask

    def transmit(self, action, truth):
        """Return rates, RIS switch flag and mode for one simulated slot."""
        if action == self.wait:
            return np.zeros(2), False, "WAIT"
        selected = self.actions[action]
        rates = evaluate(truth, selected)
        switched = selected.ris != self.base.current_ris
        self.base.current_ris = selected.ris
        return rates, switched, selected.mode

    def after_channel_advance(self):
        """Extension hook for additional simulated links."""

    def step(self, action):
        if not 0 <= action < self.n_actions:
            raise ValueError("Invalid action")
        if not self.mask()[action]:
            raise ValueError("Action is not feasible")
        prediction = self.obs["snr_db"].copy()
        truth = self.base.measurements
        radius = self.calibrator.radius()
        weight = PRIORITY_WEIGHT[self.base.priority]
        rates, switched, mode = self.transmit(action, truth)
        delivered = rates >= self.required
        reward = weight*(1.0 if delivered[0] else -1.25)
        reward += 0.5*float(delivered[1])-0.2*float(switched)
        if self.conformal:
            self.calibrator.update(prediction,truth["snr_db"],radius)
        self.base.step_count += 1
        self.base.simulator.advance()
        self.base.measurements = self.base.simulator.measure()
        self.base._history.append(self.base.measurements)
        self.obs = self.base.observe()
        self.after_channel_advance()
        done = self.base.step_count >= self.base.max_steps
        return self.state(),float(reward),done,{"mode":mode,
            "delivered":bool(delivered[0]),"secondary_delivered":bool(delivered[1]),
            "rates":rates,"coverage":self.calibrator.empirical_coverage,
            "simulation_only":True}
