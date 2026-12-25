import numpy as np
import pytest

from floodai.adaptive_access import AccessAction, choose, evaluate, rates


@pytest.mark.parametrize("mode", ["OMA", "NOMA", "RSMA"])
def test_rates_nonnegative(mode):
    result = rates([0,10],mode,0.5)
    assert result.shape == (2,)
    assert np.all(result >= 0)
    assert np.isfinite(result).all()


def test_oma_equal_time():
    assert np.allclose(rates([0,0],"OMA",0.5),[0.5,0.5])


def test_rsma_common_only():
    assert np.allclose(rates([0,10],"RSMA",1),[0.5,0.5])


def test_outage():
    obs = {"snr_db":np.full((2,1),10.0),
           "available":np.array([[True],[False]])}
    assert choose(obs) is None
    assert np.all(evaluate(obs,AccessAction("RSMA",0,0,0.5)) == 0)


def test_adaptive_selection():
    obs = {"snr_db":np.full((2,1),10.0),
           "available":np.ones((2,1),dtype=bool)}
    action = choose(obs)
    assert action is not None
    assert np.all(evaluate(obs,action) >= 0.5)
