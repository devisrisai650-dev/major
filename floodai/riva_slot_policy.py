"""Experimental RIVA V2: compare net information value per occupied slot.

The original RIVA policy is unchanged. A conditional forwarding DP tracks
both net value and the expected number of future transmission attempts.
The value-optimal single-packet plan is then normalized by expected occupied
slots. This is a heuristic index, not a globally ratio-optimal solution.
"""
from dataclasses import dataclass
from functools import lru_cache
import math

from floodai.riva_policy import RivaPolicy


@dataclass(frozen=True)
class ForwardPlan:
    value: float
    attempts: float


def forwarding_plan(probabilities, budget_ticks, cost_ticks, value, price):
    """Buffered packet; independent marginal forecasts, one attempt per slot.

    Maximize expected net utility under a hard budget and finite horizon.
    Among equal-value plans, prefer fewer expected occupied slots.
    """
    p=tuple(probabilities)
    if any(not math.isfinite(x) or not 0<=x<=1 for x in p):
        raise ValueError("Invalid probabilities")
    if type(budget_ticks) is not int or type(cost_ticks) is not int or budget_ticks<0 or cost_ticks<=0:
        raise ValueError("Invalid energy ticks")
    if any(not math.isfinite(x) or x<0 for x in (value,price)):
        raise ValueError("Invalid value or price")

    @lru_cache(maxsize=None)
    def best(t,b):
        if t==len(p):
            return ForwardPlan(0.,0.)
        wait=best(t+1,b)
        if b<cost_ticks or p[t]==0:
            return wait
        failure=best(t+1,b-cost_ticks)
        attempt=ForwardPlan(p[t]*value+(1-p[t])*failure.value-price*cost_ticks,
                            1+(1-p[t])*failure.attempts)
        if attempt.value>wait.value+1e-12:
            return attempt
        if abs(attempt.value-wait.value)<=1e-12 and attempt.attempts<wait.attempts:
            return attempt
        return wait

    return best(0,budget_ticks)


class RivaSlotPolicy(RivaPolicy):
    """Use the original direct/forward scores and normalize upload value.

    The expected occupied slots are 1 + P(upload succeeds)*E[forward attempts].
    Waiting between transmissions does not occupy radio resources. Other
    competing traffic, time-varying packet utility and future masks remain
    outside this relaxed forwarding model.
    """
    def upload_index(self):
        e=self.env
        p=e.upload_packet
        if p is None:return -math.inf
        horizon=min(p.deadline-e.clock,e.base.max_steps-e.clock)
        value=e.utility(p)
        if horizon<2 or value<=0:return -math.inf
        cu,cf=e.action_cost(e.upload),e.action_cost(e.forward)
        b=math.floor((e.remaining-cu+1e-10)/self.TICK)
        forward_ticks=round(cf/self.TICK)
        if b<forward_ticks:return -math.inf
        f=self.forecast(1,horizon)[1:]
        if not self.lookahead:f=f[:1]
        pu=self.forecast(0,1)[0]
        plan=forwarding_plan(f,b,forward_ticks,value,self.energy_price*self.TICK)
        net=pu*plan.value-self.energy_price*cu
        occupied=1+pu*plan.attempts
        return net/occupied
