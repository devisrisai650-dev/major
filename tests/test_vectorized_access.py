import numpy as np
from floodai.adaptive_access import AccessAction,evaluate,evaluate_many

def test_vectorized_matches_scalar():
    rng=np.random.default_rng(71)
    actions=[AccessAction(m,c,r,p) for m in ("OMA","NOMA","RSMA")
             for c in range(3) for r in range(8) for p in (.2,.5,.8)]
    for _ in range(20):
        obs={"snr_db":rng.uniform(-25,30,(3,8)),
             "available":rng.random((3,8))>.3}
        expected=np.array([evaluate(obs,a) for a in actions])
        np.testing.assert_allclose(evaluate_many(obs,actions),expected,rtol=1e-12,atol=1e-12)
    assert evaluate_many(obs,[]).shape==(0,2)
