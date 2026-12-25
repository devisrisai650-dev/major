import numpy as np
import torch
from floodai.flood_rise_core import rsma_rates, conformal_radius, QuantileNetwork, quantile_loss, select_action

def test_rsma_zero_common():
    common, private = rsma_rates([1,2],0,[1,0],1)
    assert common == 0
    assert np.allclose(private,[1,0])

def test_conformal_finite_sample():
    assert conformal_radius(np.zeros(9),np.arange(9),0.1) == 8
    assert np.isinf(conformal_radius([0],[1],0.1))

def test_risk_selection():
    z = [[-10,20],[3,3]]
    assert select_action(z,[True,True],0) == 0
    assert select_action(z,[True,True],1) == 1
    assert select_action(z,[False,False],1) is None

def test_network_gradient():
    net = QuantileNetwork(4,3,5)
    z = net(torch.zeros(2,4))
    assert z.shape == (2,3,5)
    loss = quantile_loss(z[:,0],torch.ones(2,5))
    loss.backward()
    assert torch.isfinite(loss)
