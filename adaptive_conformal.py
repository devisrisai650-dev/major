"""Online residual calibration for delayed channel predictions.

Adaptive coverage is empirical under temporal dependence; no conditional
coverage guarantee is claimed. Predict before updating with revealed targets.
"""
from collections import deque
import math

import numpy as np


class AdaptiveConformal:
    def __init__(self, alpha=0.1, learning_rate=0.01, window=256):
        if not 0 < alpha < 1 or learning_rate <= 0 or window < 1:
            raise ValueError("Invalid calibration settings")
        self.alpha = float(alpha)
        self.level = float(alpha)
        self.learning_rate = float(learning_rate)
        self.scores = deque(maxlen=window)
        self.count = 0
        self.covered = 0

    def radius(self):
        if self.level <= 0:
            return float("inf")
        if self.level >= 1:
            return 0.0
        k = math.ceil((len(self.scores)+1)*(1-self.level))
        if k > len(self.scores):
            return float("inf")
        return float(np.sort(self.scores)[k-1])

    def interval(self, prediction):
        p = np.asarray(prediction, dtype=float)
        if not np.isfinite(p).all():
            raise ValueError("Nonfinite prediction")
        r = self.radius()
        return p-r, p+r

    def update(self, prediction, target, issued_radius):
        """Update using the radius actually issued before target revelation.

        One update per observation matrix; max residual targets joint coverage.
        """
        p, y = np.asarray(prediction), np.asarray(target)
        if p.shape != y.shape or not p.size:
            raise ValueError("Mismatched observation shapes")
        score = float(np.max(np.abs(p-y)))
        if not np.isfinite(score) or np.isnan(issued_radius) or issued_radius < 0:
            raise ValueError("Invalid residual or issued radius")
        miss = int(score > issued_radius)
        self.count += 1
        self.covered += 1-miss
        self.level += self.learning_rate*(self.alpha-miss)
        self.scores.append(score)
        return not bool(miss)

    @property
    def empirical_coverage(self):
        return self.covered/self.count if self.count else None


def conservative_observation(observation, calibrator):
    """Copy observed CSI and mask links with unbounded lower confidence."""
    lower, _ = calibrator.interval(observation["snr_db"])
    result = dict(observation)
    result["available"] = np.asarray(observation["available"], dtype=bool) & np.isfinite(lower)
    result["snr_db"] = np.where(np.isfinite(lower), lower, -300.0)
    return result
