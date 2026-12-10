"""Deadline-aware relay continuation value (candidate research component).

A single-packet finite-horizon decision problem, not a complete network
optimizer. Probabilities must be supplied from causal estimates, never truth
from future slots. Energy uses integer ticks, not measured joules.
"""
from functools import lru_cache
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class RelayDecision:
    action: str
    value: float
    wait_value: float
    transmit_value: float | None


def relay_decision(upload_prob, forward_prob, *, budget_ticks,
                   upload_ticks, forward_ticks, packet_value,
                   energy_price=0.0, buffered=False):
    """Expected utility minus energy price; at most one hop per slot.

    Probability vectors give marginal conditional attempt probabilities per
    future slot under a frozen forecast. This model assumes conditional
    independence of outcomes and no competing packets or direct delivery.
    The first slot's availability may be represented by probability zero.
    The packet must complete within the supplied horizon.
    """
    u, f = tuple(upload_prob), tuple(forward_prob)
    if len(u) != len(f) or any(not math.isfinite(p) or not 0 <= p <= 1
                              for p in u + f):
        raise ValueError("Invalid probability horizon")
    if any(type(x) is not int for x in (budget_ticks, upload_ticks, forward_ticks)):
        raise ValueError("Energy ticks must be integers")
    if budget_ticks < 0 or min(upload_ticks, forward_ticks) <= 0:
        raise ValueError("Invalid energy ticks")
    if not all(math.isfinite(x) and x >= 0 for x in (packet_value, energy_price)):
        raise ValueError("Invalid utility or price")
    n = len(u)

    @lru_cache(maxsize=None)
    def best(t, b, at_relay):
        if t == n:
            return 0.0
        wait, attempt = choices(t, b, at_relay)
        return max(wait, attempt) if attempt is not None else wait

    def choices(t, b, at_relay):
        wait = best(t + 1, b, at_relay)
        cost = forward_ticks if at_relay else upload_ticks
        # An upload is pointless without time and energy for forwarding.
        if cost > b or (not at_relay and
                        (t + 1 >= n or b < cost + forward_ticks)):
            return wait, None
        p = f[t] if at_relay else u[t]
        if p == 0:
            return wait, None
        success = packet_value if at_relay else best(t + 1, b - cost, True)
        failure = best(t + 1, b - cost, at_relay)
        attempt = p * success + (1 - p) * failure - energy_price * cost
        return wait, attempt

    if n == 0:
        return RelayDecision("WAIT", 0.0, 0.0, None)
    wait, attempt = choices(0, budget_ticks, bool(buffered))
    # Prefer earlier positive-value service on ties; never spend for zero gain.
    if attempt is not None and attempt > 0 and attempt >= wait:
        return RelayDecision("FORWARD" if buffered else "UPLOAD", attempt, wait, attempt)
    return RelayDecision("WAIT", wait, wait, attempt)
