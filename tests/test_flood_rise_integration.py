import numpy as np
import pytest

from floodai.adaptive_conformal import AdaptiveConformal
from floodai.distributional_agent import DistributionalAgent
from floodai.flood_rise_environment import FloodRiseEnvironment


def test_conformal_feedback():
    cal = AdaptiveConformal()
    assert np.isinf(cal.radius())
    for _ in range(30):
        radius = cal.radius()
        cal.update(np.zeros((2, 2)), np.ones((2, 2)), radius)
    assert cal.radius() == pytest.approx(1.0)
    assert cal.empirical_coverage == 1.0
    before = cal.level
    assert not cal.update(np.zeros(2), np.full(2, 10.0), cal.radius())
    assert cal.level < before


@pytest.mark.parametrize("conformal", [False, True])
def test_environment_episode(conformal):
    env = FloodRiseEnvironment(seed=42, max_steps=20, conformal=conformal)
    state = env.reset("CRITICAL")
    assert np.isfinite(state).all()
    shape = state.shape
    for step in range(20):
        mask = env.mask()
        assert mask.shape == (env.n_actions,)
        assert mask[env.wait]
        valid = np.flatnonzero(mask)
        action = int(valid[0])
        state, reward, done, info = env.step(action)
        assert state.shape == shape
        assert np.isfinite(state).all()
        assert np.isfinite(reward)
        assert done == (step == 19)
        assert info["rates"].shape == (2,)
        assert info["simulation_only"]
    if conformal:
        assert env.calibrator.count == 20


def test_wait_and_invalid_action():
    env = FloodRiseEnvironment(seed=1, max_steps=2)
    env.reset("HIGH")
    assert env.mask().sum() == 1
    with pytest.raises(ValueError):
        env.step(0)
    _, _, done, info = env.step(env.wait)
    assert not done
    assert info["mode"] == "WAIT"
    assert not info["delivered"]


def test_agent_environment_training():
    env = FloodRiseEnvironment(seed=7, max_steps=12, conformal=False)
    state = env.reset("HIGH")
    agent = DistributionalAgent(len(state), env.n_actions, quantiles=7,
                                seed=7, target_period=2)
    losses = []
    for _ in range(12):
        mask = env.mask()
        action = agent.act(state, mask, env.urgency, epsilon=0.5)
        assert mask[action]
        next_state, reward, done, _ = env.step(action)
        agent.remember(state, action, reward, next_state, done,
                       env.mask(), env.urgency)
        loss = agent.train_step(batch_size=4)
        if loss is not None:
            losses.append(loss)
        state = next_state
    assert done
    assert len(losses) == 9
    assert np.isfinite(losses).all()
    assert agent.updates == 9
