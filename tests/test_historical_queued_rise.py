from datetime import datetime,timedelta,timezone
import numpy as np
from floodai.historical_freshness import Observation
from floodai.historical_queued_rise import HistoricalQueuedRise,split_history

def records():
    t=datetime(2025,1,1,tzinfo=timezone.utc)
    return [Observation("gauge","height",t+timedelta(minutes=15*i),
                       t+timedelta(minutes=15*(i+1)),float(i),"m")
            for i in range(100)]

def test_split_and_scales():
    train,test,scales,cutoff=split_history(records())
    assert len(train)==80 and len(test)==20
    assert max(r.available_at for r in train)<cutoff<=min(r.available_at for r in test)
    assert scales[("gauge","height","m")]>0

def test_historical_queue_causal_wait():
    train,_,scales,_=split_history(records())
    env=HistoricalQueuedRise(train,scales,seed=7,max_steps=5,conformal=False)
    state=env.reset()
    for i in range(5):
        assert all(r.available_at<=env.start+env.clock*env.slot for r in env.payload.values())
        next_state,_,done,info=env.step(env.wait)
        assert state.shape==next_state.shape and np.isfinite(next_state).all()
        assert not info["delivered"] and info["queue_delivered"]==0
        assert info["mean_aoi_slots"] is None and info["receiver_series_fraction"]==0
        assert info["arrivals"]==sum(info[k] for k in ("queue_delivered","expired","dropped","pending"))
        assert done==(i==4)
