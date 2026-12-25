"""Learning references for the same replay, rewards and feasibility masks."""
from collections import defaultdict
import random
import numpy as np
import torch
from floodai.distributional_agent import DistributionalAgent

class DoubleDQN(DistributionalAgent):
    def __init__(self,state_dim,actions,seed=0,**kwargs):
        super().__init__(state_dim,actions,quantiles=1,seed=seed,**kwargs)

    def act(self,state,mask,urgency=0.,epsilon=0.):
        return super().act(state,mask,0.,epsilon)

    def train_step(self,batch_size=64):
        if len(self.memory)<batch_size:return None
        batch=self.rng.sample(list(self.memory),batch_size)
        states,actions,rewards,next_states,done,masks,_=zip(*batch)
        s=torch.from_numpy(np.stack(states))
        ns=torch.from_numpy(np.stack(next_states))
        idx=torch.arange(batch_size)
        predicted=self.online(s)[idx,torch.tensor(actions),0]
        with torch.no_grad():
            online=self.online(ns)[:,:,0]
            mask=torch.from_numpy(np.stack(masks))
            chosen=online.masked_fill(~mask,-torch.inf).argmax(dim=1)
            future=self.target(ns)[idx,chosen,0]
            targets=torch.tensor(rewards,dtype=torch.float32)+self.gamma*(~torch.tensor(done))*future
        loss=torch.nn.functional.smooth_l1_loss(predicted,targets)
        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.online.parameters(),10.)
        self.optimizer.step()
        self.updates+=1
        if self.updates%self.target_period==0:self.target.load_state_dict(self.online.state_dict())
        return float(loss.detach())

class TabularQ:
    """Coarse observable state bins; not a neural-network equivalent."""
    def __init__(self,actions,seed=0,alpha=.1,gamma=.99):
        self.actions=actions
        self.rng=random.Random(seed)
        self.alpha=alpha
        self.gamma=gamma
        self.q=defaultdict(lambda:np.zeros(actions,dtype=np.float32))

    @staticmethod
    def discretize(state):
        s=np.asarray(state)
        if s.size not in (62,70):raise ValueError("Expected cooperative historical state")
        bins = [
            np.digitize(s[:24].max(),[-.1,.1,.3]),
            np.digitize(s[24:48].mean(),[.1,.5,.9]),
            np.digitize(s[48],[.1,.3,.8]),
            np.digitize(s[49],[.1,.3,.6]),
            np.digitize(s[51],[.02,.1,.3]),
            np.digitize(s[52],[.1,.3]),
            np.digitize(s[56],[.1,.4,.75]),
            int(s[57]>.5),int(s[58]>.5),int(s[59]>.5)]
        if s.size==70:
            bins.extend([int(s[62]>.5),np.digitize(s[63],[.1,.3]),int(s[65]>.5),int(s[67]>.5),np.digitize(s[69],[.25,.5,.75])])
        return tuple(int(x) for x in bins)

    def act(self,state,mask,urgency=0.,epsilon=0.):
        valid=np.flatnonzero(mask)
        if not valid.size:raise ValueError("No valid actions")
        if self.rng.random()<epsilon:return int(self.rng.choice(valid.tolist()))
        q=self.q.get(self.discretize(state))
        if q is None:return int(valid[0])
        return int(valid[np.argmax(q[valid])])

    def remember(self,state,action,reward,next_state,done,next_mask,next_urgency=0.):
        q=self.q[self.discretize(state)]
        target=float(reward)
        if not done:
            next_q=self.q[self.discretize(next_state)]
            target+=self.gamma*float(next_q[np.asarray(next_mask,dtype=bool)].max())
        q[action]+=self.alpha*(target-q[action])

    def train_step(self,batch_size=64):return None
