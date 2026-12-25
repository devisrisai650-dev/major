import numpy as np
from floodai.queued_flood_rise import QueuedFloodRise
from floodai.distributional_agent import DistributionalAgent
from experiments.train_flood_rise import episode


def test_empty_queue_wait():
    env = QueuedFloodRise(seed=1,max_steps=3,arrival_rate=0)
    state = env.reset()
    assert np.isfinite(state).all()
    assert env.mask().sum() == 1
    _, reward, _, info = env.step(env.wait)
    assert reward == 0
    assert info["arrivals"] == 0


def test_queue_accounting():
    env = QueuedFloodRise(seed=2,max_steps=20,arrival_rate=3)
    state = env.reset()
    for i in range(20):
        next_state, reward, done, info = env.step(env.wait)
        assert next_state.shape == state.shape
        assert np.isfinite(next_state).all()
        assert info["arrivals"] == sum(info[k] for k in
            ("queue_delivered","expired","dropped","pending"))
        assert info["delivered"] is False
        assert done == (i == 19)
    assert info["expired"] > 0


def test_queued_training():
    env = QueuedFloodRise(seed=3,max_steps=12,conformal=False)
    state = env.reset()
    agent = DistributionalAgent(len(state),env.n_actions,quantiles=7,seed=3)
    result = episode(env,agent,"HIGH",epsilon=.5,train=True,batch_size=4)
    assert agent.updates == 9
    assert np.isfinite(result["loss"])
    assert result["arrivals"] == sum(result[k] for k in
        ("delivered","expired","dropped","pending"))


def test_wait_after_prior_delivery_not_counted_as_delivery():
    env = QueuedFloodRise(seed=4,max_steps=3,arrival_rate=0)
    env.reset()
    # Isolate the cumulative counter from instantaneous delivery accounting.
    env.scheduler.delivered = 1
    env.scheduler.arrivals = 1
    _, _, _, info = env.step(env.wait)
    assert info["queue_delivered"] == 1
    assert info["delivered"] is False
    assert info["packet_delivered"] is False
