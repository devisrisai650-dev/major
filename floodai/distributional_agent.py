"""Experimental QR-DQN agent with semantic-conditioned lower-tail scoring."""
from collections import deque
import random

import numpy as np
import torch

from floodai.flood_rise_core import QuantileNetwork, quantile_loss, select_action


class DistributionalAgent:
    def __init__(self, state_dim, actions, quantiles=51, seed=0,
                 gamma=0.99, lr=0.0003, capacity=50000, target_period=100):
        if min(state_dim, actions, quantiles, capacity, target_period) < 1:
            raise ValueError("Dimensions and periods must be positive")
        self.rng = random.Random(seed)
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(seed)
            self.online = QuantileNetwork(state_dim, actions, quantiles)
            self.target = QuantileNetwork(state_dim, actions, quantiles)
        self.target.load_state_dict(self.online.state_dict())
        self.target.requires_grad_(False)
        self.optimizer = torch.optim.Adam(self.online.parameters(), lr=lr)
        self.memory = deque(maxlen=capacity)
        self.gamma = gamma
        self.target_period = target_period
        self.updates = 0
        self.actions = actions

    def act(self, state, mask, urgency=0.0, epsilon=0.0):
        mask = np.asarray(mask, dtype=bool)
        if mask.shape != (self.actions,) or not mask.any():
            raise ValueError("At least one valid action (including wait) required")
        if self.rng.random() < epsilon:
            return int(self.rng.choice(np.flatnonzero(mask).tolist()))
        with torch.no_grad():
            z = self.online(torch.as_tensor(state, dtype=torch.float32).reshape(1,-1))
        return select_action(z[0].numpy(), mask, urgency)

    def remember(self, state, action, reward, next_state, done, next_mask,
                 next_urgency=0.0):
        mask = np.array(next_mask, dtype=bool, copy=True)
        if mask.shape != (self.actions,) or (not done and not mask.any()):
            raise ValueError("Invalid next action mask")
        if not 0 <= action < self.actions:
            raise ValueError("Invalid action")
        self.memory.append((np.array(state, dtype=np.float32, copy=True),
                            int(action), float(reward),
                            np.array(next_state, dtype=np.float32, copy=True),
                            bool(done), mask, float(next_urgency)))

    def train_step(self, batch_size=64):
        if batch_size < 1:
            raise ValueError("Batch size must be positive")
        if len(self.memory) < batch_size:
            return None
        batch = self.rng.sample(list(self.memory), batch_size)
        states, actions, rewards, next_states, done, masks, urgency = zip(*batch)
        s = torch.from_numpy(np.stack(states))
        ns = torch.from_numpy(np.stack(next_states))
        idx = torch.arange(batch_size)
        pred = self.online(s)[idx, torch.tensor(actions)]
        with torch.no_grad():
            online_next = self.online(ns).numpy()
            choices = [0 if terminal else select_action(z, m, u)
                       for z, m, u, terminal in zip(online_next,masks,urgency,done)]
            future = self.target(ns)[idx, torch.tensor(choices)]
            target = torch.tensor(rewards,dtype=torch.float32)[:,None] + (
                self.gamma * (~torch.tensor(done))[:,None] * future)
        loss = quantile_loss(pred,target)
        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.online.parameters(),10.0)
        self.optimizer.step()
        self.updates += 1
        if self.updates % self.target_period == 0:
            self.target.load_state_dict(self.online.state_dict())
        return float(loss.detach())
